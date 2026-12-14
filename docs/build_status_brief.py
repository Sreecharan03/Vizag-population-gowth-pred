"""Render an evidence-based status brief; document work only, no dataset compute."""
from pathlib import Path
import fitz

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'results' / 'project_status_2026_12_07'
PDF = OUT / 'Vizag_GeoAI_Status_and_Refinements_Final.pdf'
NAVY=(.08,.16,.25); TEAL=(.0,.40,.43); INK=(.15,.20,.25); MUTED=(.38,.43,.47)
PALE=(.94,.97,.97); AMBER=(.65,.34,.06)
doc=fitz.open()

def txt(p, x, y, w, h, s, size=11, color=INK, bold=False):
    remaining=p.insert_textbox(fitz.Rect(x,y,x+w,y+h),s,fontsize=size,
        fontname='hebo' if bold else 'helv',color=color,lineheight=1.2)
    if remaining < 0: raise ValueError(f'Text overflow: {s[:70]}')

def page(n, title, subtitle):
    p=doc.new_page(width=595,height=842)
    p.draw_rect(fitz.Rect(0,0,595,12),color=None,fill=TEAL)
    txt(p,42,31,510,18,'VIZAG GEOAI  /  SUPERVISOR STATUS BRIEF',9,TEAL,True)
    txt(p,42,65,510,74,title,27,NAVY,True)
    txt(p,42,141,510,50,subtitle,11,MUTED)
    p.draw_line((42,795),(553,795),color=(.8,.85,.86),width=.6)
    txt(p,42,807,440,18,'7 December 2026  |  Evidence-led research; not a deployed forecast',8,MUTED)
    txt(p,520,807,35,18,f'{n} / 5',8,MUTED)
    return p

def box(p,y,title,body,h=83,color=TEAL):
    p.draw_rect(fitz.Rect(42,y,553,y+h),fill=PALE,color=None)
    p.draw_rect(fitz.Rect(42,y,46,y+h),fill=color,color=None)
    txt(p,58,y+12,477,24,title,13,color,True)
    txt(p,58,y+39,477,h-44,body,11)

def row(p,y,num,title,body):
    txt(p,42,y,35,32,num,14,TEAL,True)
    txt(p,84,y,468,24,title,13,NAVY,True)
    txt(p,84,y+27,468,52,body,11)

def link(p,y,label,url):
    txt(p,42,y,510,20,label,10,TEAL,True)
    p.insert_link({'kind':fitz.LINK_URI,'from':fitz.Rect(42,y,553,y+19),'uri':url})

p=page(1,'What are we building?','A research system to identify where urban expansion may occur in Visakhapatnam, using satellite and supporting geographic data.')
box(p,207,'The question we want to answer','For each 500 m x 500 m map cell: will its built-up share increase by at least 10 percentage points over the next two years?',91)
row(p,324,'01','Prepare observations','Organise satellite images, remove unusable cloud/shadow observations and combine clear observations for each study year.')
row(p,416,'02','Describe each area','Convert imagery, population, roads and terrain into numerical features: measurements that a model can use.')
row(p,508,'03','Learn from historical change','Create historical growth labels, separate earlier training periods from a later test period, and train a simple baseline model.')
row(p,600,'04','Check before improving','The baseline missed most growth-labelled cells. We preserved it and reopened the scientific review before further training.')
box(p,696,'Current position','Data preparation completed. Baseline evaluated. Scientific refinement in progress; no reliable future forecast claimed.',76,AMBER)

p=page(2,'What have we completed?','Phases 1-6 built the data and evaluation foundation. Phase 7 established an honest first-model benchmark. [E1-E3]')
rows=[('1-2','Boundary and inventory','Defined the study area and checked stored source identities, dates and coverage.'),
('3','Satellite processing','Processed 32 selected Sentinel-2 scenes: eight each for 2018, 2020, 2022 and 2024. Created clear-observation composites and counts.'),
('4','Grid and input features','6,371 map cells; 25,484 cell-year rows and 69 columns. Satellite, population, roads/accessibility and terrain evidence assembled.'),
('5','Historical growth labels','Dynamic World supplied model-derived built-area classes. Compared 5, 10 and 20 percentage-point rules; retained 10 as primary.'),
('6','Training and test tables','9,053 earlier-period training rows and 4,504 later-period test rows per experiment; five spatial folds with a 500 m separation gap.')]
for i,(n,t,b) in enumerate(rows): row(p,202+i*88,n,t,b)
box(p,654,'What is stored in Backblaze B2?','Raw Sentinel-2 SAFE ZIP archives (containing JPEG2000/JP2 bands); processed GeoTIFF/COG rasters; Parquet feature/label tables; JSON manifests, checksums and model results.',102)
txt(p,42,764,510,23,'COG = GeoTIFF organised for partial reads. Modal = remote compute; B2 = persistent storage.',9,MUTED)

p=page(3,'What is the problem?','The first model ran successfully, but its useful growth detection was poor. Software success is not prediction success. [E3]')
box(p,203,'Baseline: logistic regression','A simple statistical classifier using five satellite index averages only. Population, roads and terrain were prepared but were NOT inputs to this E1 baseline.',91)
for x,value,label in [(42,'746','growth-labelled test cells'),(216,'7','correctly detected'),(390,'739','missed')]:
    txt(p,x,317,162,58,value,30,TEAL,True)
    txt(p,x,375,162,40,label,10,MUTED)
box(p,432,'Recall = 7 / 746 = 0.94%','Recall means: of all growth-labelled areas, how many did we find? At the frozen 0.5 probability cutoff, the model found fewer than 1 in 100.',92,AMBER)
txt(p,42,547,510,74,'Why 83.44% accuracy is misleading\nMost test cells had a no-growth label. Predicting no growth everywhere gives the same accuracy. Therefore, this number is not evidence of a useful growth predictor.',12)
txt(p,42,641,510,68,'Two different thresholds\n10 percentage points defines the growth label (e.g. 20% built to 30% built). A 0.5 predicted probability is the separate decision cutoff used by the classifier.',11)
txt(p,42,727,510,48,'These results are measured against Dynamic World proxy labels, not independently surveyed ground truth. We have not established a single cause of the poor recall.',10,MUTED)

p=page(4,'What does the image evidence show?','We inspected 12 selected cells at 2020, 2022 and 2024. These are diagnostic examples, not a representative accuracy survey. [E4-E5]')

def panel_top(p,name,y):
    path=ROOT/'results/scientific_design_review/review-1.3.2'/f'{name}.png'
    # Embed existing image in a temporary PDF and clip the page view to RGB row.
    # No source PNG is edited and no satellite pixels are recomputed.
    im=fitz.open(path)
    wrapper=fitz.open('pdf',im.convert_to_pdf())
    r=wrapper[0].rect
    clip=fitz.Rect(0,r.height*.062,r.width,r.height*.199)
    p.show_pdf_page(fitz.Rect(42,y,553,y+117),wrapper,0,clip=clip)
    wrapper.close(); im.close()

txt(p,42,204,510,23,'A. A suspicious drop and rebound',14,NAVY,True)
panel_top(p,'EPSG32644_E1442_N3898',231)
txt(p,42,359,510,56,'Estimated built share (2020 / 2022 / 2024): 54.88% / 37.48% / 51.64%.\nCell E1442_N3898: the images do not clearly establish demolition followed by rebuilding. Interpretation: unresolved, not a confirmed wrong label.',11)
txt(p,42,441,510,23,'B. An example with visible physical change',14,NAVY,True)
panel_top(p,'EPSG32644_E1474_N3901',469)
txt(p,42,597,510,63,'Estimated built share (2020 / 2022 / 2024): 0.04% / 28.20% / 40.72%.\nCell E1474_N3901: vegetation removal and a developed surface are visible. Physical change is supported, but bare land versus completed buildings and exact built fractions still need care.',11)
box(p,687,'What we can and cannot conclude','All 36 cell-year numerical checks passed. Four reversal cases remain unresolved. Sentinel and Dynamic World share source imagery, so their agreement is not independent ground truth.',90,AMBER)

p=page(5,'What are we refining next?','The aim is trustworthy prediction, not a higher-looking score obtained by changing labels or repeatedly tuning on the test set.')
row(p,200,'1','Clarify the target and prediction date','Specify what counts as growth and which inputs were genuinely available on the forecast date. Audit road and population timing; these did not enter the E1 baseline.')
row(p,292,'2','Resolve label uncertainty','Use bounded individual-date and mask checks for ambiguous cases. Seek independent dated interpretation where available; do not automatically relabel reversals.')
row(p,384,'3','Protect the evaluation','The 2022-2024 test results have already been inspected. Agree a new evaluation protocol before model comparison; tune only within training validation.')
row(p,476,'4','Then compare stronger candidates','Compare a strong tabular model and TabPFN under the same approved protocol. Consider image-based forecasting only if spatial information justifies it. No winner chosen yet.')
txt(p,42,572,510,25,'Evidence register',15,NAVY,True)
txt(p,42,602,510,42,'E1-E2: Phase 4.4 and Phase 6 records attached inside this PDF, alongside the baseline and image-review findings. E3-E5 link to actual Modal runs (login may be required).',10,MUTED)
link(p,654,'E3  Baseline independent review: saved results reproduced', 'https://modal.com/apps/sankar132095/main/ap-IwzpfHVfUIAmNve6c72HwK')
link(p,679,'E4  Corrected image review: 350,145,520 bytes; zero writes/fits', 'https://modal.com/apps/sankar132095/main/ap-VWogwCBhGTBJIyeDs7tfjR')
link(p,704,'E5  Regression evidence: 602 tests passed; two existing warnings', 'https://modal.com/apps/sankar132095/main/ap-RzWJvdBTvoFHAvv4JDDJBx')
txt(p,42,740,510,42,'Meeting takeaway: the foundation is built, the baseline exposed a real limitation, and we are validating labels, timing and evaluation before claiming improvement.',11,TEAL,True)

if PDF.exists(): raise FileExistsError(PDF)
OUT.mkdir(parents=True,exist_ok=True)
doc.set_metadata({'title':'Vizag GeoAI | Status, Evidence and Refinements','author':'Vizag GeoAI project','subject':'Supervisor briefing, 7 December 2026'})
for name in ['phase-4.4-completion.md','phase-6-completion.md','phase-7.2-baseline.md','sentinel-image-review-findings.md']:
    doc.embfile_add(name,(ROOT/'docs'/name).read_bytes(),filename=name)
doc.save(PDF,deflate=True)
doc.close()
with fitz.open(PDF) as check:
    assert len(check)==5
    for i,p in enumerate(check):
        assert len(p.get_text())>500
        p.get_pixmap(matrix=fitz.Matrix(1,1)).save(OUT/f'final_page_{i+1}.png')
    print(f'Created {PDF}; {len(check)} pages; {PDF.stat().st_size} bytes')
