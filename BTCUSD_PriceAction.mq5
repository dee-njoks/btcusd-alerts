// BTCUSD Price Action v1.00 | MT5 Expert Advisor
// One instance per account. Attach to BTCUSD. Uses M5 regardless of chart period.
// Signals only by default. Auto modes require Algo Trading. Test with real ticks first.
#property strict
#property version "1.00"
#include <Trade/Trade.mqh>
enum RunMode { SignalsOnly, DemoOrders, RealOrders };
input RunMode Mode=SignalsOnly;
input double RiskPercent=0.5;
input double RewardMultiple=2.0;
input double MaxSpreadATR=0.15;
input bool PushToPhone=false;
input ulong Magic=20122605;
CTrade broker;
datetime seen=0;
string status="Warming up",context="";

// CORE BEGIN
// Series indexing: 0 forming, 1 most recently closed. Mirror prices for shorts.
double top(const MqlRates &b[],int i,int d){
   return d==1 ? b[i].high : -b[i].low;
}
double bottom(const MqlRates &b[],int i,int d){
   return d==1 ? b[i].low : -b[i].high;
}
double ceiling(const MqlRates &b[],int first,int count,int d){
   double x=top(b,first,d);
   for(int i=first+1;i<first+count;i++) x=MathMax(x,top(b,i,d));
   return x;
}
bool strong(const MqlRates &b[],int i,int d){
   double r=b[i].high-b[i].low;
   return r>0 && d*(b[i].close-b[i].open)>=0.55*r &&
          top(b,i,d)-d*b[i].close<=0.25*r;
}
// 1 breakout, 2 failed break, 3 second attempt. Context -1/0/1.
int setup(const MqlRates &b[],int d,int h,int m,double atr){
   if(atr<=0 || !strong(b,1,d) || b[1].high-b[1].low>2.5*atr) return 0;
   double c=d*b[1].close, pad=0.1*atr;
   if(h==d && m==d){
      double level=ceiling(b,3,20,d);
      if(strong(b,2,d) && d*b[2].close>level+pad && c>top(b,2,d))
         return 1;
      // A recent swing extreme, then two distinct attempts to resume the trend.
      int pivot=2;
      for(int i=3;i<=9;i++) if(top(b,i,d)>top(b,pivot,d)) pivot=i;
      if(pivot>=4 && top(b,1,d)>top(b,2,d) && top(b,2,d)<=top(b,3,d)
         && c>top(b,2,d) && c<top(b,pivot,d)){
         int attempts=0;
         for(int j=pivot-1;j>=2;j--)
            if(top(b,j,d)>top(b,j+1,d) && top(b,j+1,d)<=top(b,j+2,d)) attempts++;
         if(attempts==1) return 3;
      }
   }
   if(h==-d || m==-d) return 0;
   double edge=-ceiling(b,3,20,-d);
   if(d*b[2].close<edge-pad && c>edge+pad && c>top(b,2,d)) return 2;
   return 0;
}
double sizeFor(double budget,double lossPerLot,double step,double minimum,double maximum){
   if(budget<=0 || lossPerLot<=0 || step<=0 || minimum<=0 || maximum<minimum) return 0;
   double v=MathFloor(MathMin(maximum,budget/lossPerLot)/step+1e-10)*step;
   return v+1e-10<minimum || v*lossPerLot>budget+1e-8 ? 0 : v;
}
// CORE END

// EMA20 seeded with oldest close. Only closed higher-timeframe bars.
bool bias(ENUM_TIMEFRAMES tf,int &out){
   MqlRates r[];
   ArraySetAsSeries(r,true);
   if(CopyRates(_Symbol,tf,0,102,r)!=102 || r[0].time!=iTime(_Symbol,tf,0)
      || TimeCurrent()-r[0].time>=PeriodSeconds(tf)) return false;
   double ema=r[101].close,old=ema;
   for(int i=100;i>=1;i--){
      ema+=(r[i].close-ema)*2.0/21;
      if(i==4) old=ema;
   }
   out=0;
   if(r[1].close>ema && ema>old) out=1;
   if(r[1].close<ema && ema<old) out=-1;
   return true;
}
string label(int d){ return d==1?"up":(d==-1?"down":"mixed"); }
string price(double p){ return DoubleToString(p,_Digits); }
void report(string s,bool push=false){
   status=s;
   Print(_Symbol," M5 ",context," ",s);
   if(push && PushToPhone && !MQLInfoInteger(MQL_TESTER))
      if(!SendNotification(_Symbol+" M5 "+s)) Print("Push failed ",GetLastError());
}
int OnInit(){
   string sym=_Symbol;
   StringToUpper(sym);
   if(StringFind(sym,"BTCUSD")!=0 || StringFind(sym,"BTCUSDT")==0 ||
      StringFind(sym,"BTCUSDC")==0 || SymbolInfoString(_Symbol,SYMBOL_CURRENCY_PROFIT)!="USD"){
      Print("Requires a BTCUSD chart quoted in USD."); return INIT_FAILED;
   }
   if(RiskPercent<=0 || RiskPercent>2 || RewardMultiple<1 || MaxSpreadATR<=0)
      return INIT_PARAMETERS_INCORRECT;
   broker.SetExpertMagicNumber(Magic);
   broker.SetAsyncMode(false);
   broker.SetDeviationInPoints(10);
   if(!broker.SetTypeFillingBySymbol(_Symbol) && Mode!=SignalsOnly) return INIT_FAILED;
   return INIT_SUCCEEDED;
}
void OnDeinit(const int reason){Comment("");}

void evaluate(const MqlRates &b[],const MqlTick &q,int h,int m){
   context="H1 "+label(h)+" | M15 "+label(m);
   double atr=0;
   for(int i=2;i<=15;i++)
      atr+=MathMax(b[i].high,b[i+1].close)-MathMin(b[i].low,b[i+1].close);
   atr/=14;
   if(atr<=0 || q.ask<q.bid || q.ask-q.bid>MaxSpreadATR*atr){
      report("WAIT | spread or volatility filter"); return;
   }
   int d=1,k=setup(b,1,h,m,atr);
   if(k==0){ d=-1; k=setup(b,-1,h,m,atr); }
   if(k==0){report("WAIT | no confirmed setup");return;}
   string why=(d==1?"BUY":"SELL");
   why+=(k==1?" breakout + follow-through":(k==2?" failed breakout":(d==1?" High 2":" Low 2")));
   if(PositionSelect(_Symbol)){report("WAIT | existing position");return;}
   for(int i=OrdersTotal()-1;i>=0;i--)
      if(OrderGetTicket(i)>0 && OrderGetString(ORDER_SYMBOL)==_Symbol){
         report("WAIT | pending order");return;
      }
   double entry=d==1?q.ask:q.bid;
   double tick=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE);
   if(tick<=0 || MathAbs(entry-b[1].close)>0.35*atr){report("WAIT | price moved");return;}
   double anchor=-ceiling(b,1,k==3?5:2,-d);
   double sl=NormalizeDouble(d*MathFloor((anchor-0.2*atr)/tick)*tick,_Digits);
   double dist=d*(entry-sl);
   double tp=NormalizeDouble(d*MathCeil((d*entry+RewardMultiple*dist)/tick)*tick,_Digits);
   double gap=SymbolInfoInteger(_Symbol,SYMBOL_TRADE_STOPS_LEVEL)*_Point;
   if(sl<=0 || tp<=0 || dist<=gap+q.ask-q.bid || dist>4*atr){
      report("WAIT | stop distance");return;
   }
   ENUM_ORDER_TYPE side=d==1?ORDER_TYPE_BUY:ORDER_TYPE_SELL;
   double minimum=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN),pnl=0;
   if(minimum<=0 || !OrderCalcProfit(side,_Symbol,minimum,entry,sl,pnl) || pnl>=0){
      report("WAIT | cannot price risk");return;
   }
   double budget=AccountInfoDouble(ACCOUNT_EQUITY)*RiskPercent/100;
   double vol=NormalizeDouble(sizeFor(budget,-pnl/minimum,SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP),
      minimum,SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX)),8);
   string plan=why+" @ "+price(entry)+" SL "+price(sl)+" TP "+price(tp);
   if(vol<=0){report("WAIT | minimum lot exceeds risk budget | "+why);return;}
   double margin=0;
   if(!OrderCalcMargin(side,_Symbol,vol,entry,margin) || margin>AccountInfoDouble(ACCOUNT_MARGIN_FREE)*0.8){
      report("WAIT | insufficient margin buffer");return;
   }
   plan+=" lots "+DoubleToString(vol,8);
   if(Mode==SignalsOnly){report("SIGNAL "+plan,true);return;}
   long account=AccountInfoInteger(ACCOUNT_TRADE_MODE);
   bool testing=(bool)MQLInfoInteger(MQL_TESTER);
   if(!testing && !((Mode==DemoOrders && account==ACCOUNT_TRADE_MODE_DEMO) ||
                     (Mode==RealOrders && account==ACCOUNT_TRADE_MODE_REAL))){
      report("BLOCKED | account and mode mismatch");return;
   }
   if(!testing && (!TerminalInfoInteger(TERMINAL_TRADE_ALLOWED) || !MQLInfoInteger(MQL_TRADE_ALLOWED)
      || !AccountInfoInteger(ACCOUNT_TRADE_ALLOWED) || !AccountInfoInteger(ACCOUNT_TRADE_EXPERT))){
      report("BLOCKED | trading disabled");return;
   }
   bool sent=broker.PositionOpen(_Symbol,side,vol,entry,sl,tp,"BTC PA M5");
   uint code=broker.ResultRetcode();
   if(sent && (code==TRADE_RETCODE_DONE || code==TRADE_RETCODE_DONE_PARTIAL))
      report("FILL "+price(broker.ResultPrice())+" | plan "+plan,true);
   else report("CHECK ORDER | "+broker.ResultRetcodeDescription()+" | "+plan,true);
}
void OnTick(){
   MqlTick q;
   if(!SymbolInfoTick(_Symbol,q) || q.bid<=0 || q.ask<=0) return;
   MqlRates b[];
   ArraySetAsSeries(b,true);
   if(CopyRates(_Symbol,PERIOD_M5,0,23,b)!=23){Comment("Waiting for M5 history");return;}
   if(b[0].time!=seen){
      int h=0,m=0;
      if(q.time-b[0].time>30 || b[0].time-b[1].time!=300){
         seen=b[0].time;report("WAIT | next fresh M5 close");
      }else if(bias(PERIOD_H1,h) && bias(PERIOD_M15,m)){
         seen=b[0].time;
         evaluate(b,q,h,m);
      }else{Comment("Waiting for H1/M15 history");return;}
   }
   Comment("BTCUSD PRICE ACTION | ",EnumToString(Mode)," | ",context,
      "\nLive M5  O ",price(b[0].open)," H ",price(b[0].high)," L ",price(b[0].low),
      " C ",price(b[0].close)," | spread ",price(q.ask-q.bid),
      "\nDecision ",TimeToString(seen)," server time | ",status);
}
