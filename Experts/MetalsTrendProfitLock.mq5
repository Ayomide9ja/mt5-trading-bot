//+------------------------------------------------------------------+
//| MetalsTrendProfitLock.mq5                                        |
//| Ayomide Olaniran Timothy                                         |
//|                                                                  |
//| My gold/silver trend bot. H4 Donchian breakout entries, ATR      |
//| stop, and my profit-lock rule: once price moves +0.3% in my      |
//| favour, the stop trails 0.2% behind the peak so profit is       |
//| locked in instead of given back. Take-profit at +0.5%.           |
//| Risk guards: 5% daily drawdown halt, 20% max drawdown halt.      |
//| Demo first. No martingale, no grid, no averaging down.           |
//+------------------------------------------------------------------+
#property copyright "Ayomide Olaniran Timothy"
#property version   "1.00"
#property strict

#include <Trade/Trade.mqh>

input group "=== Risk ==="
input double RiskPercent        = 0.5;    // Risk per trade (% of equity)
input double DailyDrawdownPct   = 5.0;    // Halt for the day at this daily drawdown (%)
input double MaxDrawdownPct     = 20.0;   // Halt completely at this drawdown from peak (%)
input bool   CloseOnDailyHalt   = true;   // Close my positions when daily halt triggers
input bool   CloseOnMaxHalt     = true;   // Close my positions when max halt triggers

input group "=== Entry (H4 Donchian trend) ==="
input int    EntryChannel       = 20;     // Breakout channel (H4 bars)
input int    ExitChannel        = 10;     // Channel exit if profit lock disabled
input double StopATR            = 2.0;    // Initial stop (x ATR14 H4)
input double MaxSpreadPoints    = 0;      // Max spread in points (0 = no filter)

input group "=== My profit-lock rule ==="
input bool   UseProfitLock      = true;   // Lock profit once market turns blue
input double LockActivationPct  = 0.3;    // Activate lock after +0.3% move
input double TrailDistancePct   = 0.2;    // Trail stop 0.2% behind peak
input double TakeProfitPct      = 0.5;    // Take profit at +0.5% (0 = let it run)

input group "=== Safety ==="
input bool   DemoOnly           = true;   // Refuse to run on a live account
input long   MagicNumber        = 20261219;

CTrade   trade;
datetime lastH4Bar   = 0;
double   dayStartEquity = 0;
int      dayOfYear   = -1;
bool     dailyHalted = false;
bool     maxHalted   = false;
double   peakPrice   = 0;   // favourable extreme for my open position
ulong    trackedTicket = 0;

string PeakKey() { return "MTPL_peak_" + _Symbol + "_" + IntegerToString(MagicNumber); }

//+------------------------------------------------------------------+
int OnInit()
{
   if(DemoOnly && AccountInfoInteger(ACCOUNT_TRADE_MODE) != ACCOUNT_TRADE_MODE_DEMO)
   {
      Print("MetalsTrendProfitLock: DemoOnly=true and this is not a demo account. Refusing to start.");
      return INIT_FAILED;
   }
   trade.SetExpertMagicNumber(MagicNumber);
   trade.SetDeviationInPoints(30);
   dayStartEquity = AccountInfoDouble(ACCOUNT_EQUITY);
   MqlDateTime dt; TimeToStruct(TimeCurrent(), dt);
   dayOfYear = dt.day_of_year;
   if(GlobalVariableCheck(PeakKey()))
      peakPrice = GlobalVariableGet(PeakKey());
   Print("MetalsTrendProfitLock by Ayomide Olaniran Timothy started on ", _Symbol,
         " | risk ", RiskPercent, "% | daily halt ", DailyDrawdownPct,
         "% | max halt ", MaxDrawdownPct, "% | lock +", LockActivationPct,
         "% trail ", TrailDistancePct, "% TP ", TakeProfitPct, "%");
   return INIT_SUCCEEDED;
}

//+------------------------------------------------------------------+
bool MyPosition(ulong &ticket, double &volume, double &openPrice, long &type, double &sl)
{
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong t = PositionGetTicket(i);
      if(t == 0) continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol) continue;
      if(PositionGetInteger(POSITION_MAGIC) != MagicNumber) continue;
      ticket    = t;
      volume    = PositionGetDouble(POSITION_VOLUME);
      openPrice = PositionGetDouble(POSITION_PRICE_OPEN);
      type      = PositionGetInteger(POSITION_TYPE);
      sl        = PositionGetDouble(POSITION_SL);
      return true;
   }
   return false;
}

void CloseMyPosition(const string reason)
{
   ulong ticket; double vol, open; long type; double sl;
   if(MyPosition(ticket, vol, open, type, sl))
   {
      if(trade.PositionClose(ticket))
         Print("Closed position ", ticket, " (", reason, ")");
      else
         Print("Close failed ", ticket, " retcode ", trade.ResultRetcode(), " ", trade.ResultRetcodeDescription());
   }
   peakPrice = 0; trackedTicket = 0;
   GlobalVariableDel(PeakKey());
}

//+------------------------------------------------------------------+
//| Drawdown guards                                                  |
//+------------------------------------------------------------------+
void CheckDrawdownGuards()
{
   double equity = AccountInfoDouble(ACCOUNT_EQUITY);
   MqlDateTime dt; TimeToStruct(TimeCurrent(), dt);
   if(dt.day_of_year != dayOfYear)
   {
      dayOfYear = dt.day_of_year;
      dayStartEquity = equity;
      dailyHalted = false;
      Print("New day. Day-start equity ", DoubleToString(dayStartEquity, 2));
   }
   if(!dailyHalted && dayStartEquity > 0 &&
      equity <= dayStartEquity * (1.0 - DailyDrawdownPct / 100.0))
   {
      dailyHalted = true;
      Print("DAILY DRAWDOWN HALT: equity ", DoubleToString(equity, 2),
            " is down ", DailyDrawdownPct, "% from day start. No new trades today.");
      if(CloseOnDailyHalt) CloseMyPosition("daily drawdown halt");
   }
   string peakEqKey = "MTPL_peakEquity_" + IntegerToString(AccountInfoInteger(ACCOUNT_LOGIN));
   double peakEq = GlobalVariableCheck(peakEqKey) ? GlobalVariableGet(peakEqKey) : equity;
   if(equity > peakEq) { peakEq = equity; GlobalVariableSet(peakEqKey, peakEq); }
   if(!maxHalted && peakEq > 0 && equity <= peakEq * (1.0 - MaxDrawdownPct / 100.0))
   {
      maxHalted = true;
      Print("MAX DRAWDOWN HALT: equity ", DoubleToString(equity, 2),
            " is down ", MaxDrawdownPct, "% from peak ", DoubleToString(peakEq, 2),
            ". EA halted until manually reset (delete global variable ", peakEqKey, ").");
      if(CloseOnMaxHalt) CloseMyPosition("max drawdown halt");
   }
}

//+------------------------------------------------------------------+
//| Profit lock: once +0.3% blue, trail 0.2% behind the peak,       |
//| never below breakeven + spread. TP set at entry (+0.5%).         |
//+------------------------------------------------------------------+
void ManageProfitLock()
{
   if(!UseProfitLock) return;
   ulong ticket; double vol, open; long type; double sl;
   if(!MyPosition(ticket, vol, open, type, sl)) { peakPrice = 0; trackedTicket = 0; return; }
   if(ticket != trackedTicket) { trackedTicket = ticket; peakPrice = open; }

   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   double spread = ask - bid;
   int digits = (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS);
   double stopsLevel = SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) * _Point;

   if(type == POSITION_TYPE_BUY)
   {
      if(bid > peakPrice) { peakPrice = bid; GlobalVariableSet(PeakKey(), peakPrice); }
      double movePct = (peakPrice - open) / open * 100.0;
      if(movePct < LockActivationPct) return;
      double lockStop = MathMax(peakPrice * (1.0 - TrailDistancePct / 100.0), open + spread);
      lockStop = NormalizeDouble(lockStop, digits);
      if(lockStop > sl && lockStop < bid - stopsLevel)
      {
         if(trade.PositionModify(ticket, lockStop, PositionGetDouble(POSITION_TP)))
            Print("Profit locked: SL moved to ", DoubleToString(lockStop, digits),
                  " (peak +", DoubleToString(movePct, 2), "%)");
      }
   }
   else
   {
      if(peakPrice == 0 || ask < peakPrice) { peakPrice = ask; GlobalVariableSet(PeakKey(), peakPrice); }
      double movePct = (open - peakPrice) / open * 100.0;
      if(movePct < LockActivationPct) return;
      double lockStop = MathMin(peakPrice * (1.0 + TrailDistancePct / 100.0), open - spread);
      lockStop = NormalizeDouble(lockStop, digits);
      if((sl == 0 || lockStop < sl) && lockStop > ask + stopsLevel)
      {
         if(trade.PositionModify(ticket, lockStop, PositionGetDouble(POSITION_TP)))
            Print("Profit locked: SL moved to ", DoubleToString(lockStop, digits),
                  " (peak +", DoubleToString(movePct, 2), "%)");
      }
   }
}

//+------------------------------------------------------------------+
//| Channel exit (only when profit lock is disabled)                |
//+------------------------------------------------------------------+
void ManageChannelExit()
{
   if(UseProfitLock) return;
   ulong ticket; double vol, open; long type; double sl;
   if(!MyPosition(ticket, vol, open, type, sl)) return;
   double highs[], lows[];
   if(CopyHigh(_Symbol, PERIOD_H4, 1, ExitChannel, highs) < ExitChannel) return;
   if(CopyLow(_Symbol, PERIOD_H4, 1, ExitChannel, lows) < ExitChannel) return;
   double close1 = iClose(_Symbol, PERIOD_H4, 1);
   if(type == POSITION_TYPE_BUY && close1 < lows[ArrayMinimum(lows)])
      CloseMyPosition("10-bar channel exit");
   if(type == POSITION_TYPE_SELL && close1 > highs[ArrayMaximum(highs)])
      CloseMyPosition("10-bar channel exit");
}

//+------------------------------------------------------------------+
double LotForRisk(double stopDistance)
{
   double equity = AccountInfoDouble(ACCOUNT_EQUITY);
   double riskMoney = equity * RiskPercent / 100.0;
   double tickValue = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE);
   double tickSize  = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   if(tickValue <= 0 || tickSize <= 0 || stopDistance <= 0) return 0;
   double lossPerLot = stopDistance / tickSize * tickValue;
   double lots = riskMoney / lossPerLot;
   double minLot = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double maxLot = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   double step   = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   lots = MathFloor(lots / step) * step;
   if(lots < minLot) return 0;   // account too small for this stop; skip, never oversize
   return MathMin(lots, maxLot);
}

//+------------------------------------------------------------------+
void CheckEntry()
{
   if(dailyHalted || maxHalted) return;
   ulong ticket; double vol, open; long type; double sl;
   if(MyPosition(ticket, vol, open, type, sl)) return;
   if(MaxSpreadPoints > 0 &&
      SymbolInfoInteger(_Symbol, SYMBOL_SPREAD) > MaxSpreadPoints) return;

   double highs[], lows[], closes[];
   if(CopyHigh(_Symbol, PERIOD_H4, 2, EntryChannel, highs) < EntryChannel) return;
   if(CopyLow(_Symbol, PERIOD_H4, 2, EntryChannel, lows) < EntryChannel) return;
   if(CopyClose(_Symbol, PERIOD_H4, 1, 1, closes) < 1) return;
   double close1 = closes[0];
   int side = 0;
   if(close1 > highs[ArrayMaximum(highs)]) side = 1;
   else if(close1 < lows[ArrayMinimum(lows)]) side = -1;
   if(side == 0) return;

   int atrHandle = iATR(_Symbol, PERIOD_H4, 14);
   double atrBuf[];
   if(atrHandle == INVALID_HANDLE || CopyBuffer(atrHandle, 0, 1, 1, atrBuf) < 1)
   { if(atrHandle != INVALID_HANDLE) IndicatorRelease(atrHandle); return; }
   double atr = atrBuf[0];
   IndicatorRelease(atrHandle);
   if(atr <= 0) return;

   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   double entry = (side == 1 ? ask : bid);
   double stopDistance = StopATR * atr;
   double stop = entry - side * stopDistance;
   double tp = (TakeProfitPct > 0 ? entry * (1.0 + side * TakeProfitPct / 100.0) : 0);
   int digits = (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS);
   stop = NormalizeDouble(stop, digits);
   tp = NormalizeDouble(tp, digits);
   double lots = LotForRisk(stopDistance);
   if(lots <= 0) { Print("Skip entry: minimum lot would exceed ", RiskPercent, "% risk."); return; }

   bool ok = (side == 1)
      ? trade.Buy(lots, _Symbol, ask, stop, tp, "Ayomide metals trend")
      : trade.Sell(lots, _Symbol, bid, stop, tp, "Ayomide metals trend");
   if(ok)
   {
      peakPrice = entry;
      Print((side == 1 ? "BUY " : "SELL "), lots, " ", _Symbol, " @ ", DoubleToString(entry, digits),
            " SL ", DoubleToString(stop, digits), " TP ", DoubleToString(tp, digits));
   }
   else
      Print("Entry failed retcode ", trade.ResultRetcode(), " ", trade.ResultRetcodeDescription());
}

//+------------------------------------------------------------------+
void OnTick()
{
   CheckDrawdownGuards();
   ManageProfitLock();
   datetime barTime = iTime(_Symbol, PERIOD_H4, 0);
   if(barTime != lastH4Bar)
   {
      lastH4Bar = barTime;
      ManageChannelExit();
      CheckEntry();
   }
}
//+------------------------------------------------------------------+
