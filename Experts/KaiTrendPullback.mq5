//+------------------------------------------------------------------+
//| KaiTrendPullback.mq5                                             |
//| Demo-first trend-pullback Expert Advisor for MetaTrader 5.       |
//|                                                                  |
//| Strategy v1 (intentionally simple and testable):                 |
//|   * H1 trend: EMA50 vs EMA200, with a minimum separation filter  |
//|   * M15 trigger: pullback to EMA20, then a closed-bar reclaim    |
//|   * RSI confirmation, ATR stop/target, session + spread filters  |
//|   * Fixed-fractional risk, daily loss / trade / loss-streak caps |
//|                                                                  |
//| This is a research/demo EA. It is NOT a promise of profit.       |
//| DemoOnly defaults to true and blocks live accounts.              |
//+------------------------------------------------------------------+
#property copyright "Kai / Ayomide research build"
#property version   "1.00"
#property strict

#include <Trade/Trade.mqh>

input group "Safety"
input bool   DemoOnly              = true;   // Block live accounts
input double RiskPercent           = 0.50;   // % of equity risked per trade
input double DailyLossPercent      = 2.00;   // Stop for the day at this realized loss %
input int    MaxTradesPerDay       = 3;
input int    MaxConsecutiveLosses  = 2;      // Stop for the day after this streak
input bool   AllowMinLotIfTooSmall = false;  // Never silently exceed planned risk

input group "Strategy"
input int    FastTrendEMA          = 50;     // H1
input int    SlowTrendEMA          = 200;    // H1
input int    PullbackEMA           = 20;     // M15
input int    RSIPeriod             = 14;     // M15
input int    ATRPeriod             = 14;
input double MinTrendSeparationATR = 0.20;   // H1 EMA gap must exceed this x H1 ATR
input double StopATRMultiple       = 1.50;
input double TargetATRMultiple     = 2.25;   // 1.5R at the default stop
input bool   MoveToBreakevenAt1R   = true;
input double BreakevenBufferPoints = 20.0;

input group "Execution filters (broker server time)"
input int    SessionStartHour      = 8;      // Inclusive
input int    SessionEndHour        = 20;     // Exclusive
input int    FridayCutoffHour      = 18;     // No new trades at/after this on Friday
input double MaxSpreadPoints       = 35.0;   // Tune per symbol/broker
input ulong  MagicNumber           = 26071901;
input ulong  SlippagePoints        = 20;

CTrade trade;

int handleFastH1  = INVALID_HANDLE;
int handleSlowH1  = INVALID_HANDLE;
int handlePullM15 = INVALID_HANDLE;
int handleRsiM15  = INVALID_HANDLE;
int handleAtrM15  = INVALID_HANDLE;
int handleAtrH1   = INVALID_HANDLE;

datetime lastBarTime = 0;

//+------------------------------------------------------------------+
//| Helpers                                                          |
//+------------------------------------------------------------------+
bool ReadBuffer(const int handle, const int shift, const int count, double &values[])
{
   ArraySetAsSeries(values, true);
   return CopyBuffer(handle, 0, shift, count, values) == count;
}

datetime DayStart(const datetime when)
{
   MqlDateTime dt;
   TimeToStruct(when, dt);
   dt.hour = 0;
   dt.min  = 0;
   dt.sec  = 0;
   return StructToTime(dt);
}

bool IsDemoAccount()
{
   return (ENUM_ACCOUNT_TRADE_MODE)AccountInfoInteger(ACCOUNT_TRADE_MODE) ==
          ACCOUNT_TRADE_MODE_DEMO;
}

bool PositionAlreadyOpen()
{
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0)
         continue;
      if(PositionGetString(POSITION_SYMBOL) == _Symbol &&
         (ulong)PositionGetInteger(POSITION_MAGIC) == MagicNumber)
         return true;
   }
   return false;
}

// Realized P/L, entries today, and trailing loss streak for this EA/symbol.
bool DailyStats(double &realizedPL, int &entriesToday, int &lossStreak)
{
   realizedPL   = 0.0;
   entriesToday = 0;
   lossStreak   = 0;

   datetime start = DayStart(TimeCurrent());
   if(!HistorySelect(start, TimeCurrent()))
      return false;

   // First pass: totals. Deals are normally returned chronologically.
   int total = HistoryDealsTotal();
   double outcomes[];
   ArrayResize(outcomes, 0);

   for(int i = 0; i < total; i++)
   {
      ulong ticket = HistoryDealGetTicket(i);
      if(ticket == 0)
         continue;
      if(HistoryDealGetString(ticket, DEAL_SYMBOL) != _Symbol)
         continue;
      if((ulong)HistoryDealGetInteger(ticket, DEAL_MAGIC) != MagicNumber)
         continue;

      ENUM_DEAL_ENTRY entry =
         (ENUM_DEAL_ENTRY)HistoryDealGetInteger(ticket, DEAL_ENTRY);

      if(entry == DEAL_ENTRY_IN)
         entriesToday++;

      if(entry == DEAL_ENTRY_OUT || entry == DEAL_ENTRY_INOUT)
      {
         double pl = HistoryDealGetDouble(ticket, DEAL_PROFIT) +
                     HistoryDealGetDouble(ticket, DEAL_SWAP) +
                     HistoryDealGetDouble(ticket, DEAL_COMMISSION);
         realizedPL += pl;
         int n = ArraySize(outcomes);
         ArrayResize(outcomes, n + 1);
         outcomes[n] = pl;
      }
   }

   for(int i = ArraySize(outcomes) - 1; i >= 0; i--)
   {
      if(outcomes[i] < 0.0)
         lossStreak++;
      else
         break;
   }
   return true;
}

bool SessionAllowed()
{
   MqlDateTime dt;
   TimeToStruct(TimeCurrent(), dt);

   // 0=Sunday ... 6=Saturday in MqlDateTime.day_of_week.
   if(dt.day_of_week == 0 || dt.day_of_week == 6)
      return false;
   if(dt.hour < SessionStartHour || dt.hour >= SessionEndHour)
      return false;
   if(dt.day_of_week == 5 && dt.hour >= FridayCutoffHour)
      return false;
   return true;
}

double NormalizeVolumeDown(double volume)
{
   double minVol  = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double maxVol  = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   double step    = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   if(step <= 0.0)
      step = 0.01;

   volume = MathFloor(volume / step) * step;
   volume = MathMin(volume, maxVol);

   int digits = 2;
   double s = step;
   while(s < 1.0 && digits < 8)
   {
      s *= 10.0;
      digits++;
   }
   volume = NormalizeDouble(volume, digits);

   if(volume < minVol)
      return AllowMinLotIfTooSmall ? minVol : 0.0;
   return volume;
}

double LotSizeForRisk(const double stopDistance)
{
   double equity    = AccountInfoDouble(ACCOUNT_EQUITY);
   double tickValue = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE);
   double tickSize  = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   if(equity <= 0.0 || tickValue <= 0.0 || tickSize <= 0.0 || stopDistance <= 0.0)
      return 0.0;

   double riskMoney   = equity * RiskPercent / 100.0;
   double lossPerLot  = (stopDistance / tickSize) * tickValue;
   if(lossPerLot <= 0.0)
      return 0.0;
   return NormalizeVolumeDown(riskMoney / lossPerLot);
}

void SetFillingMode()
{
   long filling = SymbolInfoInteger(_Symbol, SYMBOL_FILLING_MODE);
   if((filling & SYMBOL_FILLING_IOC) == SYMBOL_FILLING_IOC)
      trade.SetTypeFilling(ORDER_FILLING_IOC);
   else if((filling & SYMBOL_FILLING_FOK) == SYMBOL_FILLING_FOK)
      trade.SetTypeFilling(ORDER_FILLING_FOK);
   else
      trade.SetTypeFilling(ORDER_FILLING_RETURN);
}

void ManageBreakeven()
{
   if(!MoveToBreakevenAt1R)
      return;

   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);

   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0)
         continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol ||
         (ulong)PositionGetInteger(POSITION_MAGIC) != MagicNumber)
         continue;

      ENUM_POSITION_TYPE type =
         (ENUM_POSITION_TYPE)PositionGetInteger(POSITION_TYPE);
      double open = PositionGetDouble(POSITION_PRICE_OPEN);
      double sl   = PositionGetDouble(POSITION_SL);
      double tp   = PositionGetDouble(POSITION_TP);
      if(sl <= 0.0)
         continue;

      double buffer = BreakevenBufferPoints * _Point;
      if(type == POSITION_TYPE_BUY && sl < open)
      {
         double initialRisk = open - sl;
         if(bid - open >= initialRisk)
         {
            double newSL = NormalizeDouble(open + buffer, _Digits);
            if(newSL > sl && newSL < bid)
               trade.PositionModify(ticket, newSL, tp);
         }
      }
      else if(type == POSITION_TYPE_SELL && sl > open)
      {
         double initialRisk = sl - open;
         if(open - ask >= initialRisk)
         {
            double newSL = NormalizeDouble(open - buffer, _Digits);
            if(newSL < sl && newSL > ask)
               trade.PositionModify(ticket, newSL, tp);
         }
      }
   }
}

//+------------------------------------------------------------------+
//| Lifecycle                                                        |
//+------------------------------------------------------------------+
int OnInit()
{
   if(RiskPercent <= 0.0 || RiskPercent > 2.0)
   {
      Print("KaiTrendPullback: RiskPercent must be >0 and <=2 for this demo build.");
      return INIT_PARAMETERS_INCORRECT;
   }
   if(StopATRMultiple <= 0.0 || TargetATRMultiple <= StopATRMultiple)
   {
      Print("KaiTrendPullback: target multiple must exceed stop multiple.");
      return INIT_PARAMETERS_INCORRECT;
   }
   if(DemoOnly && !IsDemoAccount())
   {
      Print("KaiTrendPullback: DemoOnly=true, refusing to run on a non-demo account.");
      return INIT_FAILED;
   }

   handleFastH1  = iMA(_Symbol, PERIOD_H1,  FastTrendEMA, 0, MODE_EMA, PRICE_CLOSE);
   handleSlowH1  = iMA(_Symbol, PERIOD_H1,  SlowTrendEMA, 0, MODE_EMA, PRICE_CLOSE);
   handlePullM15 = iMA(_Symbol, PERIOD_M15, PullbackEMA,  0, MODE_EMA, PRICE_CLOSE);
   handleRsiM15  = iRSI(_Symbol, PERIOD_M15, RSIPeriod, PRICE_CLOSE);
   handleAtrM15  = iATR(_Symbol, PERIOD_M15, ATRPeriod);
   handleAtrH1   = iATR(_Symbol, PERIOD_H1,  ATRPeriod);

   if(handleFastH1 == INVALID_HANDLE || handleSlowH1 == INVALID_HANDLE ||
      handlePullM15 == INVALID_HANDLE || handleRsiM15 == INVALID_HANDLE ||
      handleAtrM15 == INVALID_HANDLE || handleAtrH1 == INVALID_HANDLE)
   {
      Print("KaiTrendPullback: failed to create indicator handles, error ",
            GetLastError());
      return INIT_FAILED;
   }

   trade.SetExpertMagicNumber(MagicNumber);
   trade.SetDeviationInPoints(SlippagePoints);
   SetFillingMode();

   Print("KaiTrendPullback v1.00 initialized on ", _Symbol,
         " | DemoOnly=", DemoOnly,
         " | Risk%=", DoubleToString(RiskPercent, 2),
         " | Attach to M15; trend is read from H1.");
   return INIT_SUCCEEDED;
}

void OnDeinit(const int reason)
{
   if(handleFastH1  != INVALID_HANDLE) IndicatorRelease(handleFastH1);
   if(handleSlowH1  != INVALID_HANDLE) IndicatorRelease(handleSlowH1);
   if(handlePullM15 != INVALID_HANDLE) IndicatorRelease(handlePullM15);
   if(handleRsiM15  != INVALID_HANDLE) IndicatorRelease(handleRsiM15);
   if(handleAtrM15  != INVALID_HANDLE) IndicatorRelease(handleAtrM15);
   if(handleAtrH1   != INVALID_HANDLE) IndicatorRelease(handleAtrH1);
}

//+------------------------------------------------------------------+
//| Main tick                                                        |
//+------------------------------------------------------------------+
void OnTick()
{
   ManageBreakeven();

   // Evaluate signals once, on a newly opened M15 bar, using closed bars.
   datetime currentBar = iTime(_Symbol, PERIOD_M15, 0);
   if(currentBar == 0 || currentBar == lastBarTime)
      return;
   lastBarTime = currentBar;

   if(DemoOnly && !IsDemoAccount())
      return;
   if(!SessionAllowed())
      return;
   if(PositionAlreadyOpen())
      return;

   double realizedPL;
   int entriesToday, lossStreak;
   if(!DailyStats(realizedPL, entriesToday, lossStreak))
      return;
   if(entriesToday >= MaxTradesPerDay)
      return;
   if(lossStreak >= MaxConsecutiveLosses)
      return;

   double balance = AccountInfoDouble(ACCOUNT_BALANCE);
   if(balance > 0.0 && realizedPL <= -balance * DailyLossPercent / 100.0)
      return;

   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   if(ask <= 0.0 || bid <= 0.0 || ask < bid)
      return;
   if((ask - bid) / _Point > MaxSpreadPoints)
      return;

   double fastH1[], slowH1[], atrH1[];
   double pullM15[], rsiM15[], atrM15[];
   if(!ReadBuffer(handleFastH1,  1, 1, fastH1)  ||
      !ReadBuffer(handleSlowH1,  1, 1, slowH1)  ||
      !ReadBuffer(handleAtrH1,   1, 1, atrH1)   ||
      !ReadBuffer(handlePullM15, 1, 2, pullM15) ||
      !ReadBuffer(handleRsiM15,  1, 2, rsiM15)  ||
      !ReadBuffer(handleAtrM15,  1, 1, atrM15))
      return;

   MqlRates rates[];
   ArraySetAsSeries(rates, true);
   if(CopyRates(_Symbol, PERIOD_M15, 0, 4, rates) < 4)
      return;

   double atr = atrM15[0];
   if(atr <= 0.0 || atrH1[0] <= 0.0)
      return;

   // Skip abnormal/news-spike candles.
   if(rates[1].high - rates[1].low > 2.5 * atr)
      return;

   bool trendUp =
      fastH1[0] > slowH1[0] &&
      (fastH1[0] - slowH1[0]) > MinTrendSeparationATR * atrH1[0];
   bool trendDown =
      fastH1[0] < slowH1[0] &&
      (slowH1[0] - fastH1[0]) > MinTrendSeparationATR * atrH1[0];

   // pullM15[0]/rsiM15[0] = last closed bar; [1] = bar before it.
   bool longSignal =
      trendUp &&
      rates[2].low <= pullM15[1] &&
      rates[1].close > pullM15[0] &&
      rates[1].close > rates[1].open &&
      rsiM15[0] > 50.0 && rsiM15[0] < 72.0 &&
      rsiM15[0] > rsiM15[1];

   bool shortSignal =
      trendDown &&
      rates[2].high >= pullM15[1] &&
      rates[1].close < pullM15[0] &&
      rates[1].close < rates[1].open &&
      rsiM15[0] < 50.0 && rsiM15[0] > 28.0 &&
      rsiM15[0] < rsiM15[1];

   if(!longSignal && !shortSignal)
      return;

   double stopDistance   = StopATRMultiple * atr;
   double targetDistance = TargetATRMultiple * atr;

   long stopsLevel = SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL);
   double minDistance = (stopsLevel + 1) * _Point;
   if(stopDistance < minDistance || targetDistance < minDistance)
   {
      Print("KaiTrendPullback: ATR stop/target inside broker stops level; skipping.");
      return;
   }

   double lots = LotSizeForRisk(stopDistance);
   if(lots <= 0.0)
   {
      Print("KaiTrendPullback: calculated lot below broker minimum at planned risk; ",
            "skipping instead of over-risking.");
      return;
   }

   bool sent = false;
   if(longSignal)
   {
      double sl = NormalizeDouble(ask - stopDistance, _Digits);
      double tp = NormalizeDouble(ask + targetDistance, _Digits);
      sent = trade.Buy(lots, _Symbol, ask, sl, tp, "KaiTrendPullback v1 long");
   }
   else
   {
      double sl = NormalizeDouble(bid + stopDistance, _Digits);
      double tp = NormalizeDouble(bid - targetDistance, _Digits);
      sent = trade.Sell(lots, _Symbol, bid, sl, tp, "KaiTrendPullback v1 short");
   }

   Print("KaiTrendPullback signal=", longSignal ? "LONG" : "SHORT",
         " lots=", DoubleToString(lots, 2),
         " ATR=", DoubleToString(atr, _Digits),
         " sent=", sent,
         " retcode=", trade.ResultRetcode(),
         " ", trade.ResultRetcodeDescription());
}
//+------------------------------------------------------------------+
