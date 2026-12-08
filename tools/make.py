import json, datetime as dt, sys
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.drawing.image import Image as XLImage
D=json.load(open(sys.argv[2] if len(sys.argv)>2 else 'data.json'))
OUT=sys.argv[1]
RED='DB0000'; INK='1C1C1C'
HF=Font(name='Arial',bold=True,color='FFFFFF',size=11); HFILL=PatternFill('solid',fgColor=INK)
BF=Font(name='Arial',size=11); LINK=Font(name='Arial',size=11,color='0563C1',underline='single')
TITLE=Font(name='Arial',bold=True,size=20,color=RED); SUB=Font(name='Arial',size=11,color='5F5F5F')
WRAP=Alignment(wrap_text=True,vertical='top'); TOP=Alignment(vertical='top')
THIN=Border(bottom=Side(style='thin',color='E2E2E2'))
ALT=PatternFill('solid',fgColor='F7F7F7'); MINE=PatternFill('solid',fgColor='FDE8E8')
date=lambda s:dt.date.fromisoformat(s)
SEASON='https://claude.ai/artifact/ALuhxZpnSXj59RNBm7NnAR'; APP='https://chereksd15.github.io/chs-percussion/'
FOLDER='https://drive.google.com/drive/folders/1kCTZaUIpDqV8PoDZUQ6hqRNZQNcTloiu?usp=drive_link'
REC='https://drive.google.com/file/d/1A65uWnWEyY78ztA-Yurn_wUcjQvGs4F8/view?usp=drive_link'
SCORE='https://drive.google.com/file/d/1V-jX6nYQShvaE1sRRc3JEAGH3tiTnLfG/view?usp=drive_link'

def table(ws,r0,heads,rows,widths,links=()):
    for c,h in enumerate(heads,1):
        x=ws.cell(r0,c,h);x.font=HF;x.fill=HFILL;x.alignment=Alignment(vertical='center',wrap_text=True)
    ws.row_dimensions[r0].height=22
    for i,row in enumerate(rows):
        r=r0+1+i
        for c,v in enumerate(row,1):
            x=ws.cell(r,c,v);x.font=BF;x.alignment=WRAP;x.border=THIN
            if isinstance(v,dt.date):x.number_format='ddd, mmm d, yyyy'
            if i%2:x.fill=ALT
        for c,(text,url) in links(row) if callable(links) else []:
            if url:
                x=ws.cell(r,c,text);x.hyperlink=url;x.font=LINK
    for c,w in enumerate(widths,1):ws.column_dimensions[ws.cell(1,c).column_letter].width=w
    ws.freeze_panes=ws.cell(r0+1,1)
    ws.auto_filter.ref=f"A{r0}:{ws.cell(r0,len(heads)).column_letter}{r0+len(rows)}"

def head(ws,title,sub):
    ws['A1']=title;ws['A1'].font=TITLE;ws['A2']=sub;ws['A2'].font=SUB
    ws.row_dimensions[1].height=30;ws.sheet_view.showGridLines=False

wb=Workbook()
# ---- Start Here
ws=wb.active;ws.title='Start Here';ws.sheet_view.showGridLines=False
try:
    img=XLImage(__import__('os').path.join(__import__('os').path.dirname(__file__),'..','img','cardinal.png'));img.width=img.height=72;ws.add_image(img,'A1')
except Exception as e:print('logo skipped',e)
ws.column_dimensions['A'].width=12;ws.column_dimensions['B'].width=30;ws.column_dimensions['C'].width=80
for r in range(1,5):ws.row_dimensions[r].height=20
ws['B1']='Columbus Percussion';ws['B1'].font=TITLE
ws['B2']='Solo & Ensemble 2026–27';ws['B2'].font=Font(name='Arial',bold=True,size=13)
ws['B3']='Thursdays in the Columbus High School band room, Nov 19, 2026 to Apr 22, 2027.';ws['B3'].font=SUB
rows=[('Season page','Open the season page →',SEASON,'Everything for students: schedule, solos, Starry Night parts, lesson notes.'),
('App (optional)','Open the app →',APP,'Install: iPhone, open in Safari, Share, Add to Home Screen. Android, open in Chrome, menu, Install app.'),
('Starry Night music','All parts (folder) →',FOLDER,''),
('Starry Night recording','Listen →',REC,''),
('Starry Night full score','Open the score →',SCORE,''),
('District Solo & Ensemble','Saturday, Feb 27, 2027','',''),
('State Solo & Ensemble','Saturday, Apr 24, 2027','','')]
r=6;ws.cell(r,2,'Links and dates').font=Font(name='Arial',bold=True,size=13,color=RED);r+=1
for a,t,u,note in rows:
    ws.cell(r,2,a).font=Font(name='Arial',bold=True,size=11)
    x=ws.cell(r,3,t);x.font=LINK if u else BF
    if u:x.hyperlink=u
    if note:
        r+=1;y=ws.cell(r,3,note);y.font=SUB;y.alignment=WRAP
    r+=1
r+=1;ws.cell(r,2,'In this workbook').font=Font(name='Arial',bold=True,size=13,color=RED);r+=1
for a,b in [('Schedule','Every Thursday and festival, with times, who comes, the Starry Night goal and what to bring.'),('Solo Pieces','Each student’s solo or duet, WSMA event, music and recording links.'),('Starry Night Parts','Who plays which part, with a link to each part.'),('Ensemble Goals','How far into Starry Night to learn by each ensemble night.'),('Lesson Notes','Notes from each lesson, the same ones students see on the season page.')]:
    ws.cell(r,2,a).font=Font(name='Arial',bold=True,size=11);x=ws.cell(r,3,b);x.font=BF;x.alignment=WRAP;r+=1
ws.cell(r+1,2,f'Updated {dt.date.today():%b %-d, %Y} from the season page.').font=SUB

# ---- Schedule
ws=wb.create_sheet('Schedule');head(ws,'Schedule','Every Thursday in the band room, plus the two festival Saturdays.')
ENS=D['ENS']
BRING={'E':'Sticks, mallets, Starry Night part, pencil, water','L':'Solo music, sticks or mallets, pencil','D':'Everything: solo, duet and Starry Night music. Stay the whole time.','S':'Your music, sticks and mallets','F':'Good luck!','B':''}
rows=[]
for n in D['nights']:
    d=date(n['d']);sl=n['slots']
    if n['k']=='B':rows.append([d,d.strftime('%A'),n['name'],'','No rehearsal','','',''] );continue
    times=[s['t'] for s in sl if '–' in s['t']]
    t='All day' if n['sat'] else (f"{times[0].split('–')[0]}–{sorted(s.split('–')[1] for s in times)[-1]}" if times else '')
    if n['k']=='L': who='Lesson students: '+', '.join(f"{s['who']} {s['t']}" for s in sl)
    elif n['k']=='E': who='All ensemble'+(''.join(f"; {s['who']} lesson {s['t']}" for s in sl if s.get('who')))
    else: who='; '.join(s['what'] for s in sl)
    what='; '.join(s['what'] for s in sl if s.get('all')) or 'Six 30-minute solo lessons'
    g=''
    if n['d'] in ENS: g=D['LEVELS'][ENS.index(n['d'])][0]
    rows.append([d,d.strftime('%A'),n['name'],t,who,what,g,BRING.get(n['k'],'')])
table(ws,4,['Date','Day','Night','Time','Who comes','What','Starry Night goal','What to bring'],rows,[18,11,30,13,46,40,16,40])
for i,row in enumerate(rows):
    if row[4]=='No rehearsal':
        for c in range(1,9):ws.cell(5+i,c).font=Font(name='Arial',size=11,color='9A9A9A',italic=True)

# ---- Solo Pieces
ws=wb.create_sheet('Solo Pieces');head(ws,'Solo Pieces','Each student’s solo and duet for District Solo & Ensemble.')
def lt(w):
    if w in D['SOLO']:return 'Lesson nights, '+D['SOLO_T'][D['SOLO'].index(w)]
    return {'Lily':'Ensemble nights, 7:45–8:15','Samantha':'Ensemble nights, 8:20–8:50'}.get(w,'—')
rows=[];LK=[]
for w in D['ALL']:
    ps=D['PIECES'].get(w)
    if not ps:
        rows.append([w,'Ensemble only','—','','','','','','','','',''] );LK.append({});continue
    for k,p in enumerate(ps):
        p=p+['']*(9-len(p))
        rows.append([w,'Duet' if k else 'Solo',p[0],p[1],p[2],p[3],'Confirmed' if p[5] else 'Suggested','On the WSMA list' if p[4]=='list' else 'Needs permission',lt(w) if not k else '',p[7] or '','Open music' if p[6] else 'Coming soon','Listen' if p[8] else ''])
        LK.append({11:p[6],12:p[8]})
idx={id(r):i for i,r in enumerate(rows)}
table(ws,4,['Student','Type','Piece','Composer','Plays on','WSMA event','Status','WSMA list','Lesson','In the book','Music','Recording'],rows,[13,14,28,18,32,28,12,18,26,34,13,11],
      links=lambda row:[(c,(row[c-1],u)) for c,u in LK[idx[id(row)]].items()])

# ---- Starry Night Parts
ws=wb.create_sheet('Starry Night Parts');head(ws,'Starry Night Parts','John Willmarth, for percussion ensemble. 10 required parts, 1 optional.')
ws['A3']='WSMA approved: Event 5918, Misc. Percussion Ensemble · Class A · 10 performers · District at Poynette, Sat Feb 27, 2027. Attach the printed approval to the judge’s score.';ws['A3'].font=Font(bold=True,color='2E7D32')
rows=[[p[0],D['ASSIGN'].get(p[0],'Open'),'Required' if p[2] else 'Optional',p[1],'Open part' if D['PARTLINK'].get(p[0]) else ''] for p in D['PARTS']]
table(ws,4,['Part','Player','Required','Instruments and notes','Music'],rows,[24,14,11,60,13],links=lambda row:[(5,(row[4],D['PARTLINK'].get(row[0])))])

# ---- Ensemble Goals
ws=wb.create_sheet('Ensemble Goals');head(ws,'Ensemble Goals','Learn the whole piece by the last ensemble rehearsal before the Feb 25 dress rehearsal. 149 bars, 3/4 throughout.')
rows=[[date(d),D['LEVELS'][i][0],D['LEVELS'][i][1]] for i,d in enumerate(ENS)]
table(ws,4,['Ensemble night','Goal','Bars to learn · tempo'],rows,[20,16,40])
for r in range(5,5+len(rows)):ws.row_dimensions[r].height=48

# ---- Lesson Notes
ws=wb.create_sheet('Lesson Notes');head(ws,'Lesson Notes','Notes from each lesson. Students see these on the season page under Lesson notes.')
rows=[]
for n in D['nights']:
    for s in n['slots']:
        if s.get('what')=='Lesson':
            rows.append([date(n['d']),s['who'],s['t'],D['NOTES'].get(n['d']+'|'+s['who'],'')])
rows.sort(key=lambda r:(r[0],r[2]))
table(ws,4,['Lesson date','Student','Time','Note'],rows,[20,14,13,80])
for i,row in enumerate(rows):
    if row[3]:
        for c in range(1,5):ws.cell(5+i,c).fill=MINE
        ws.row_dimensions[5+i].height=max(18,15*(row[3].count('\n')+1)+6)
print('lesson rows',len(rows),'with notes',sum(1 for r in rows if r[3]))
wb.save(OUT);print('saved',OUT)
