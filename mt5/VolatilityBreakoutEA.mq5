//+------------------------------------------------------------------+
//|                                        VolatilityBreakoutEA.mq5  |
//|        Volatility Breakout & Trend Following - M15 (XAUUSD/idx)  |
//+------------------------------------------------------------------+
//| Strategy summary                                                 |
//|  - Regime filter : ATR(fast)/ATR(slow) below a threshold         |
//|                    (volatility compression before the breakout)  |
//|  - Trigger       : close of bar [1] outside the Donchian channel |
//|                    built on bars [2 .. Donchian+1], rising ADX   |
//|                    above a minimum, full-bodied breakout candle  |
//|  - Risk          : fixed % of balance, SL = k * ATR(fast)        |
//|  - Management    : breakeven, then Chandelier Exit trailing,     |
//|                    optional end-of-day forced close              |
//| All decisions are taken ONLY at the opening of a new bar, using  |
//| closed-bar data (index [1] and older).                           |
//+------------------------------------------------------------------+
#property copyright "Trading project"
#property version   "1.00"
#property description "Volatility Breakout & Trend Following EA (new-bar logic, 1 position max)"

#include <Trade\Trade.mqh>

//--- inputs
input ulong  InpMagicNumber      = 202601; // Magic number
input double InpRiskPercent      = 1.0;    // Risk per trade (% of balance)
input int    InpAtrFast          = 14;     // Fast ATR period
input int    InpAtrSlow          = 100;    // Slow (regime) ATR period
input double InpAtrRatioMax      = 0.75;   // Max ATR_Fast / ATR_Slow ratio
input int    InpDonchianPeriod   = 20;     // Donchian breakout period
input int    InpAdxPeriod        = 14;     // ADX period
input double InpAdxMin           = 22.0;   // Minimum ADX
input double InpSlAtrMult        = 2.0;    // Initial SL (x ATR fast)
input double InpBeAtrMult        = 1.5;    // Breakeven trigger (x ATR fast)
input int    InpChandelierPeriod = 10;     // Chandelier lookback (bars)
input double InpChandelierMult   = 2.5;    // Chandelier distance (x ATR fast)
input int    InpStartHour        = 8;      // Entry window start hour (server time)
input int    InpEndHour          = 16;     // Entry window end hour (server time, excluded)
input int    InpForceCloseHour   = 21;     // Force close hour (server time), -1 = disabled

//--- globals
CTrade   g_trade;
int      g_hAtrFast   = INVALID_HANDLE;
int      g_hAtrSlow   = INVALID_HANDLE;
int      g_hAdx       = INVALID_HANDLE;
datetime g_lastBarTime = 0;

//+------------------------------------------------------------------+
//| Expert initialization                                            |
//+------------------------------------------------------------------+
int OnInit()
  {
   //--- basic input validation
   if(InpRiskPercent <= 0.0 || InpAtrFast < 1 || InpAtrSlow < 1 || InpDonchianPeriod < 1 ||
      InpAdxPeriod < 1 || InpChandelierPeriod < 1 || InpSlAtrMult <= 0.0 ||
      InpStartHour < 0 || InpStartHour > 23 || InpEndHour < 0 || InpEndHour > 24 ||
      InpForceCloseHour < -1 || InpForceCloseHour > 23)
     {
      PrintFormat("[%s] Invalid input parameters, EA not started.", __FUNCTION__);
      return(INIT_PARAMETERS_INCORRECT);
     }

   //--- indicator handles
   g_hAtrFast = iATR(_Symbol, _Period, InpAtrFast);
   g_hAtrSlow = iATR(_Symbol, _Period, InpAtrSlow);
   g_hAdx     = iADX(_Symbol, _Period, InpAdxPeriod);
   if(g_hAtrFast == INVALID_HANDLE || g_hAtrSlow == INVALID_HANDLE || g_hAdx == INVALID_HANDLE)
     {
      PrintFormat("[%s] Failed to create indicator handles (error %d).", __FUNCTION__, GetLastError());
      return(INIT_FAILED);
     }

   //--- trade object setup
   g_trade.SetExpertMagicNumber(InpMagicNumber);
   g_trade.SetDeviationInPoints(20);
   g_trade.SetTypeFillingBySymbol(_Symbol);
   g_trade.SetMarginMode();

   g_lastBarTime = 0;
   return(INIT_SUCCEEDED);
  }

//+------------------------------------------------------------------+
//| Expert deinitialization                                          |
//+------------------------------------------------------------------+
void OnDeinit(const int reason)
  {
   if(g_hAtrFast != INVALID_HANDLE) { IndicatorRelease(g_hAtrFast); g_hAtrFast = INVALID_HANDLE; }
   if(g_hAtrSlow != INVALID_HANDLE) { IndicatorRelease(g_hAtrSlow); g_hAtrSlow = INVALID_HANDLE; }
   if(g_hAdx     != INVALID_HANDLE) { IndicatorRelease(g_hAdx);     g_hAdx     = INVALID_HANDLE; }
  }

//+------------------------------------------------------------------+
//| Expert tick: everything happens only on a new bar                |
//+------------------------------------------------------------------+
void OnTick()
  {
   if(!IsNewBar())
      return;

   //--- read closed-bar data
   double atrFast[], atrSlow[], adx[];
   MqlRates rates[];
   ArraySetAsSeries(atrFast, true);
   ArraySetAsSeries(atrSlow, true);
   ArraySetAsSeries(adx, true);
   ArraySetAsSeries(rates, true);

   const int barsNeeded = (int)MathMax(InpDonchianPeriod + 2, InpChandelierPeriod + 1);
   if(CopyBuffer(g_hAtrFast, 0, 0, 3, atrFast) < 3 ||
      CopyBuffer(g_hAtrSlow, 0, 0, 3, atrSlow) < 3 ||
      CopyBuffer(g_hAdx, MAIN_LINE, 0, 3, adx) < 3 ||
      CopyRates(_Symbol, _Period, 0, barsNeeded, rates) < barsNeeded)
     {
      PrintFormat("[%s] Not enough data yet (error %d). Retrying next bar.", __FUNCTION__, GetLastError());
      g_lastBarTime = 0;                       // retry on next tick
      return;
     }
   if(atrFast[1] <= 0.0 || atrSlow[1] <= 0.0)
      return;

   MqlDateTime now;
   TimeToStruct(TimeCurrent(), now);

   //--- 1) manage the open position (if any)
   ulong ticket = 0;
   if(SelectOwnPosition(ticket))
     {
      ManagePosition(ticket, rates, atrFast[1], now.hour);
      return;                                  // max 1 position: no new entries while one is open
     }

   //--- 2) look for a new entry
   CheckEntry(rates, atrFast, atrSlow, adx, now.hour);
  }

//+------------------------------------------------------------------+
//| True only on the first tick of a new bar                         |
//+------------------------------------------------------------------+
bool IsNewBar()
  {
   const datetime barTime = iTime(_Symbol, _Period, 0);
   if(barTime == 0 || barTime == g_lastBarTime)
      return(false);
   g_lastBarTime = barTime;
   return(true);
  }

//+------------------------------------------------------------------+
//| Select this EA's position on this symbol                         |
//+------------------------------------------------------------------+
bool SelectOwnPosition(ulong &ticket)
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      const ulong t = PositionGetTicket(i);
      if(t == 0)
         continue;
      if(PositionGetString(POSITION_SYMBOL) == _Symbol &&
         (ulong)PositionGetInteger(POSITION_MAGIC) == InpMagicNumber)
        {
         ticket = t;
         return(true);
        }
     }
   return(false);
  }

//+------------------------------------------------------------------+
//| Entry logic on closed bar [1]                                    |
//+------------------------------------------------------------------+
void CheckEntry(const MqlRates &rates[], const double &atrFast[], const double &atrSlow[],
                const double &adx[], const int hour)
  {
   //--- time filter
   if(hour < InpStartHour || hour >= InpEndHour)
      return;
   if(InpForceCloseHour >= 0 && hour >= InpForceCloseHour)
      return;

   //--- regime filter: volatility compression
   const double ratio = atrFast[1] / atrSlow[1];
   if(ratio >= InpAtrRatioMax)
      return;

   //--- Donchian channel on bars [2 .. Donchian+1]
   double upper = -DBL_MAX, lower = DBL_MAX;
   for(int i = 2; i <= InpDonchianPeriod + 1; i++)
     {
      upper = MathMax(upper, rates[i].high);
      lower = MathMin(lower, rates[i].low);
     }

   const double close1 = rates[1].close;
   const double open1  = rates[1].open;
   const bool   adxOk  = (adx[1] > InpAdxMin && adx[1] > adx[2]);
   if(!adxOk)
      return;

   const bool longSignal  = (close1 > upper && (close1 - open1) > 0.5 * atrFast[1]);
   const bool shortSignal = (close1 < lower && (open1 - close1) > 0.5 * atrFast[1]);
   if(!longSignal && !shortSignal)
      return;

   const double slDistance = InpSlAtrMult * atrFast[1];
   if(longSignal)
      OpenPosition(ORDER_TYPE_BUY, slDistance, ratio, adx[1]);
   else
      OpenPosition(ORDER_TYPE_SELL, slDistance, ratio, adx[1]);
  }

//+------------------------------------------------------------------+
//| Lot size from risk %, tick value/size, volume limits and margin  |
//+------------------------------------------------------------------+
double CalculateLots(const ENUM_ORDER_TYPE type, const double price, const double slDistance)
  {
   const double tickValue = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE);
   const double tickSize  = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   const double volMin    = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   const double volMax    = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   const double volStep   = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   if(tickValue <= 0.0 || tickSize <= 0.0 || volStep <= 0.0 || slDistance <= 0.0)
     {
      PrintFormat("[%s] Invalid symbol specs (tickValue=%.5f tickSize=%.5f step=%.5f).", __FUNCTION__, tickValue, tickSize, volStep);
      return(0.0);
     }

   //--- money at risk and loss per 1 lot over the SL distance
   const double riskMoney   = AccountInfoDouble(ACCOUNT_BALANCE) * (InpRiskPercent / 100.0);
   const double lossPerLot  = (slDistance / tickSize) * tickValue;
   double lots = riskMoney / lossPerLot;

   //--- normalize down to the volume step (never round up: risk must not exceed the target)
   lots = MathFloor(lots / volStep + 1e-9) * volStep;     // epsilon avoids 0.2999.. -> 0.29
   lots = MathMin(lots, volMax);
   if(lots < volMin)
     {
      PrintFormat("[%s] Computed lots %.4f below minimum %.4f: trade skipped (risk would exceed %.2f%%).",
                  __FUNCTION__, lots, volMin, InpRiskPercent);
      return(0.0);
     }

   //--- margin check (reduce size if free margin is not enough)
   double margin = 0.0;
   const double freeMargin = AccountInfoDouble(ACCOUNT_MARGIN_FREE);
   if(!OrderCalcMargin(type, _Symbol, lots, price, margin))
     {
      PrintFormat("[%s] OrderCalcMargin failed (error %d).", __FUNCTION__, GetLastError());
      return(0.0);
     }
   if(margin > freeMargin && margin > 0.0)
     {
      lots = MathFloor((lots * freeMargin / margin * 0.95) / volStep) * volStep;
      if(lots < volMin)
        {
         PrintFormat("[%s] Not enough free margin (needed %.2f, free %.2f): trade skipped.", __FUNCTION__, margin, freeMargin);
         return(0.0);
        }
      PrintFormat("[%s] Lots reduced to %.4f for free margin.", __FUNCTION__, lots);
     }

   //--- round to the number of decimals of the volume step
   const int volDigits = (int)MathMax(0.0, MathCeil(-MathLog10(volStep)));
   return(NormalizeDouble(lots, volDigits));
  }

//+------------------------------------------------------------------+
//| Open a market position with SL, no TP                            |
//+------------------------------------------------------------------+
void OpenPosition(const ENUM_ORDER_TYPE type, const double slDistance, const double ratio, const double adx1)
  {
   const double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   const double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   const double price = (type == ORDER_TYPE_BUY) ? ask : bid;
   double sl = (type == ORDER_TYPE_BUY) ? ask - slDistance : bid + slDistance;
   sl = NormalizeDouble(sl, _Digits);

   //--- respect the broker minimum stop distance
   const double stopsLevel = (double)SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) * _Point;
   if(MathAbs(price - sl) < stopsLevel)
     {
      PrintFormat("[%s] SL distance %.5f below broker stops level %.5f: trade skipped.", __FUNCTION__, MathAbs(price - sl), stopsLevel);
      return;
     }

   const double lots = CalculateLots(type, price, slDistance);
   if(lots <= 0.0)
      return;

   const bool ok = (type == ORDER_TYPE_BUY)
                   ? g_trade.Buy(lots, _Symbol, 0.0, sl, 0.0, "VolBreakout long")
                   : g_trade.Sell(lots, _Symbol, 0.0, sl, 0.0, "VolBreakout short");
   if(ok && (g_trade.ResultRetcode() == TRADE_RETCODE_DONE || g_trade.ResultRetcode() == TRADE_RETCODE_PLACED))
      PrintFormat("[OPEN] %s %.2f lots @ %s  SL=%s  ATRratio=%.2f  ADX=%.1f",
                  (type == ORDER_TYPE_BUY ? "LONG" : "SHORT"), lots, DoubleToString(g_trade.ResultPrice(), _Digits),
                  DoubleToString(sl, _Digits), ratio, adx1);
   else
      PrintFormat("[ERROR] Open %s failed: retcode=%u (%s)",
                  (type == ORDER_TYPE_BUY ? "LONG" : "SHORT"), g_trade.ResultRetcode(), g_trade.ResultRetcodeDescription());
  }

//+------------------------------------------------------------------+
//| EOD close, breakeven, Chandelier trailing (new bar only)         |
//+------------------------------------------------------------------+
void ManagePosition(const ulong ticket, const MqlRates &rates[], const double atr1, const int hour)
  {
   if(!PositionSelectByTicket(ticket))
      return;

   const ENUM_POSITION_TYPE type = (ENUM_POSITION_TYPE)PositionGetInteger(POSITION_TYPE);
   const double entry    = PositionGetDouble(POSITION_PRICE_OPEN);
   const double curSL    = PositionGetDouble(POSITION_SL);
   const double curTP    = PositionGetDouble(POSITION_TP);
   const double close1   = rates[1].close;
   const double spreadPx = (double)SymbolInfoInteger(_Symbol, SYMBOL_SPREAD) * _Point;
   const double stopsLvl = (double)SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) * _Point;
   const double bid      = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   const double ask      = SymbolInfoDouble(_Symbol, SYMBOL_ASK);

   //--- 1) end-of-day forced close
   if(InpForceCloseHour >= 0 && hour >= InpForceCloseHour)
     {
      if(g_trade.PositionClose(ticket))
         PrintFormat("[EOD] Position #%I64u closed at %02d:00 server time.", ticket, hour);
      else
         PrintFormat("[ERROR] EOD close failed: retcode=%u (%s)", g_trade.ResultRetcode(), g_trade.ResultRetcodeDescription());
      return;
     }

   double newSL = curSL;
   bool   beDone = false;

   if(type == POSITION_TYPE_BUY)
     {
      //--- 2) breakeven
      beDone = (curSL >= entry);
      if(!beDone && close1 >= entry + InpBeAtrMult * atr1)
        {
         const double beSL = NormalizeDouble(entry + spreadPx, _Digits);
         if(beSL > curSL && bid - beSL >= stopsLvl)
           {
            if(ModifySL(ticket, beSL, curTP))
              {
               PrintFormat("[BE] LONG #%I64u SL moved to breakeven %s", ticket, DoubleToString(beSL, _Digits));
               newSL = beSL;
               beDone = true;
              }
           }
        }
      //--- 3) Chandelier trailing, only after breakeven
      if(beDone)
        {
         double hh = -DBL_MAX;
         for(int i = 1; i <= InpChandelierPeriod; i++)
            hh = MathMax(hh, rates[i].high);
         const double chSL = NormalizeDouble(hh - InpChandelierMult * atr1, _Digits);
         if(chSL > newSL && bid - chSL >= stopsLvl)          // never against the trade
           {
            if(ModifySL(ticket, chSL, curTP))
               PrintFormat("[TRAIL] LONG #%I64u SL %s -> %s", ticket, DoubleToString(newSL, _Digits), DoubleToString(chSL, _Digits));
           }
        }
     }
   else if(type == POSITION_TYPE_SELL)
     {
      //--- 2) breakeven
      beDone = (curSL > 0.0 && curSL <= entry);
      if(!beDone && close1 <= entry - InpBeAtrMult * atr1)
        {
         const double beSL = NormalizeDouble(entry - spreadPx, _Digits);
         if((curSL == 0.0 || beSL < curSL) && beSL - ask >= stopsLvl)
           {
            if(ModifySL(ticket, beSL, curTP))
              {
               PrintFormat("[BE] SHORT #%I64u SL moved to breakeven %s", ticket, DoubleToString(beSL, _Digits));
               newSL = beSL;
               beDone = true;
              }
           }
        }
      //--- 3) Chandelier trailing, only after breakeven
      if(beDone)
        {
         double ll = DBL_MAX;
         for(int i = 1; i <= InpChandelierPeriod; i++)
            ll = MathMin(ll, rates[i].low);
         const double chSL = NormalizeDouble(ll + InpChandelierMult * atr1, _Digits);
         if((newSL == 0.0 || chSL < newSL) && chSL - ask >= stopsLvl)   // never against the trade
           {
            if(ModifySL(ticket, chSL, curTP))
               PrintFormat("[TRAIL] SHORT #%I64u SL %s -> %s", ticket, DoubleToString(newSL, _Digits), DoubleToString(chSL, _Digits));
           }
        }
     }
  }

//+------------------------------------------------------------------+
//| Modify SL keeping TP, with error logging                         |
//+------------------------------------------------------------------+
bool ModifySL(const ulong ticket, const double sl, const double tp)
  {
   if(g_trade.PositionModify(ticket, NormalizeDouble(sl, _Digits), NormalizeDouble(tp, _Digits)) &&
      g_trade.ResultRetcode() == TRADE_RETCODE_DONE)
      return(true);
   PrintFormat("[ERROR] Modify SL #%I64u to %s failed: retcode=%u (%s)",
               ticket, DoubleToString(sl, _Digits), g_trade.ResultRetcode(), g_trade.ResultRetcodeDescription());
   return(false);
  }
//+------------------------------------------------------------------+
