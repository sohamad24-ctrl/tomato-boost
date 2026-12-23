"""Regenerate the two-page decision brief from validated results."""
import json
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit

out=Path('output/pdf/boost.pdf')
out.parent.mkdir(parents=True,exist_ok=True)
data=json.loads(Path('analysis/study.json').read_text())
r=data['rollout']
a=data['incident']
q=[x['result'] for x in json.loads(Path('analysis/answers.json').read_text())]
assert round(r['iroas'][0],2)==.48 and q[9]['delta']==-396176
c=Canvas(str(out),pagesize=A4,invariant=1)
c.setTitle('Tomato Boost | Executive decision brief')
c.setAuthor('Tomato Ads analysis')
W,H=A4
ink='#192638'
gray='#485970'
line='#DDE3EA'
green='#08735E'
red='#D5392F'


def box(x,y,w,h,col,radius=0):
    c.setFillColor(HexColor(col))
    c.roundRect(x,H-y-h,w,h,radius,fill=1,stroke=0)


def text(x,y,t,size=10,color=ink,bold=False,right=False):
    c.setFillColor(HexColor(color))
    c.setFont('Helvetica-Bold' if bold else 'Helvetica',size)
    (c.drawRightString if right else c.drawString)(x,H-y,str(t))


def para(x,y,t,width=510,size=10.8,leading=15,col=gray):
    for s in simpleSplit(t,'Helvetica',size,width):
        text(x,y,s,size,col)
        y+=leading
    return y


def page(n,title,tag):
    box(0,0,W,5,red)
    text(40,37,'tomato',18,red,True)
    text(105,37,'/   BOOST    +    '+tag,9,gray,True)
    text(W-40,37,'INDIA AI OPEN     /     DATA ANALYST',8.5,gray,True,True)
    box(40,50,W-80,1,line)
    text(40,90,title,24,ink,True)
    box(40,790,W-80,1,line)
    text(40,810,'Tomato Ads v1    /    6 Apr - 4 Oct 2026    /    All amounts in INR',8.5,gray)
    text(W-40,810,f'{n:02d}   /   02',9,gray,True,True)


def label(y,s):
    text(40,y,s,14,ink,True)


def item(y,num,title,detail):
    text(40,y,num,10,red,True)
    text(67,y,title,11,ink,True)
    para(67,y+16,detail,480,10.1,13.5)


page(1,'Keep Boost. Retire the 3x sales promise.','CFO MEMO')
para(40,117,'Restaurants paid for clicks that preceded orders. A city rollout suggests a much smaller gain in total sales. The data still allows for no lift at all.',505,12,17)
box(40,157,515,84,'#F0F4F7',9)
for i,(title,value,caption) in enumerate([
    ('CREDITED RETURN',f"{r['naive']:.2f}x",'24-hour attribution'),
    ('ESTIMATED LIFT',f"{r['iroas'][0]:.2f}x",'95% interval -0.33x to 1.30x'),
    ('EXTRA ORDERS',f"{r['orders']['total'][0]:,.0f}",'95% interval -290 to 4,072')]):
    x=54+169*i
    text(x,178,title,8,gray,True)
    text(x,207,value,22,green if i==1 else ink,True)
    text(x,226,caption,8.6,gray)
text(40,258,'Matched scope    /    Four early cities, 1 June - 26 July    /    19.06 lakh spent on ads',9,gray)
label(293,'What changed after launch?')
text(40,313,'Average delivered orders per city per week',9.5,gray)
for color,name,x in [(green,'Early launch',374),('#5164AD','Later launch',465)]:
    box(x,306,7,7,color,3)
    text(x+11,313,name,8.5,gray)
box(303,335,237,113,'#EDF7F3')
def cy(v): return 447-(v-3100)/320*112
for val in [3100,3200,3300,3400]:
    text(70,cy(val)+3,f'{val:,}',8,gray,False,True)
    box(78,cy(val),462,.55,line)
for key,color in [('late','#5164AD'),('early',green)]:
    pts=[(78+i*30.8,cy(v)) for i,v in enumerate(r['orders'][key])]
    c.setStrokeColor(HexColor(color))
    c.setFillColor(HexColor(color))
    c.setLineWidth(1.9)
    for (x,y),(xx,yy) in zip(pts,pts[1:]): c.line(x,H-y,xx,H-yy)
    for x,y in pts: c.circle(x,H-y,2,stroke=0,fill=1)
for x,t in [(78,'6 Apr'),(201,'4 May'),(324,'1 Jun'),(448,'29 Jun'),(518,'20 Jul')]:
    text(x-4,462,t,8.5,gray)
para(40,488,'Bengaluru, Chennai, Hyderabad and Pune gained about 59 more deliveries per city-week than five later markets after subtracting the pre-launch gap. Across 32 city-weeks, the estimated extra GMV was 9.22 lakh. Orders shifted between local restaurants cancel out in city totals.',510,10.6,14)
label(553,'What to do next')
item(577,'01','Change the sales pitch.','Show credited sales and spend together. Stop using a click match to guarantee incremental returns. Keep current bids capped while the impact is uncertain.')
item(631,'02','Test lower bids in a controlled pilot.','Randomly hold back comparable geographic areas and compare total orders and contribution after advertising costs. Expand only where incremental margin covers the spend.')
item(685,'03','Target the next test, then verify.','Jaipur and Ahmedabad led attributed returns during weeks 17-26. Test a small budget shift there with a 5% cap per city. High historical return alone cannot establish marginal lift.')
box(40,736,515,40,'#F1F4F8',6)
para(50,752,'Method    /    Eight weeks before and after 1 June. Welch intervals use nine city changes. The pre-launch slope gap was +1.48 orders per week (95% interval -12.78 to 15.73). Parallel trends remain an assumption.',490,8.7,12)
c.showPage()
page(2,'A checkout failure explains most of the dip','OPERATIONS')
para(40,117,'Kolkata lost 3.96 lakh of delivered GMV in week 21, down 20.91%. Sales elsewhere offset the decline. Across India, GMV rose 0.67% during the same week.',510,12,17)
label(176,'Kolkata   /   17-23 August vs 24-30 August')
headers=['Week','Sessions','Conversion','Order value','Deliveries','GMV']
xs=[50,185,277,367,448,543]
box(40,190,515,24,'#EEF2F6',4)
for j,h in enumerate(headers): text(xs[j],206,h,9,gray,True,j>0)
for i,(s,conv,v,n,g,att,fail) in enumerate(a['rows']):
    y=232+i*23
    for j,h in enumerate([f'W{20+i}',f'{s:,}',f'{conv:.2%}',f'{v:.2f}',f'{n:,}',f'{g:,.0f}']):
        text(xs[j],y,h,10,red if i==1 else ink,i==1,j>0)
    box(40,y+7,515,.55,line)
label(315,'Where the 3.96 lakh went')
for i,(v,t) in enumerate(zip(a['bridge'],['Fewer sessions','Lower conversion','Smaller baskets'])):
    y=341+23*i
    text(40,y,t,10,ink)
    box(156,y-9,290,9,'#EEF2F6',3)
    box(156,y-9,290*(-v)/396176,9,red if i==1 else '#8696AA',3)
    text(545,y,f'{v:,.0f}',10,ink,True,True)
para(40,411,'Delivered orders per session drove 84.4% of the decline. Contributions average all six replacement orders for sessions, conversion and average order value. Rounded amounts may differ by one rupee.',508,9.6,13)
label(464,'The failure is concentrated in Android UPI')
for i,(_,version,attempts,failures,_,_) in enumerate(a['groups'][1:4]):
    x=40+174*i
    box(x,478,166,73,'#FFF0ED' if i==1 else '#F1F4F8',7)
    text(x+12,497,'VERSION '+version,8,gray,True)
    text(x+12,522,f'{failures/attempts:.2%}',18,red if i==1 else ink,True)
    text(x+12,539,f'{failures} failed out of {attempts}',9,gray)
para(40,575,'Version 7.4.0 appeared on 24-29 August. The failure rate fell on 30 August with 7.4.1. Rain rose from 13.0 to 34.4 mm per day, but traffic fell only 1.4%. The build and payment path warrant investigation. Request-level logs are needed to separate an app defect from a gateway incident.',512,10.5,14.5)
label(643,'Estimated loss    /    577 deliveries and 3.40 lakh')
para(40,664,'Apply the prior Android UPI failure rate (21 of 1,468) to 940 attempts. Allow for normal cancellations and use the average failed basket to value lost deliveries. This explains about 86% of the city decline. Repeat attempts could overstate the loss. Avoid adding it to the decomposition above.',512,10.4,14)
box(40,715,515,60,'#E8F5F1',7)
text(52,734,'Release decision',10,green,True)
para(52,750,'Pause affected builds, check gateway error codes and monitor failure rates by payment method and version. Resume rollout only when success rates match a stable comparison group.',488,9.7,13)
c.showPage()
c.save()
