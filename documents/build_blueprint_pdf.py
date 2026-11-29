"""Regenerate the visual design summary: python3 documents/build_blueprint_pdf.py.

Requires reportlab. This documentation utility does not run the application.
Keep narrative below synchronized with README and the numbered design contracts.
"""
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor, white
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader

ROOT = Path(__file__).resolve().parent
DEST = ROOT / "Fravli-Blueprint.pdf"
W, H = 1080, 720
INK, MUTED, GREEN = map(HexColor, ['#17211D', '#52625B', '#0B6B50'])
c = canvas.Canvas(str(DEST), pagesize=(W, H))
c.setTitle('Fravli - Product and architecture blueprint')
c.setAuthor('Mouaaz Farrukh')
styles = {
    'body': ParagraphStyle('body', fontName='Helvetica', fontSize=14, leading=21, textColor=INK),
    'small': ParagraphStyle('small', fontName='Helvetica', fontSize=11, leading=16, textColor=MUTED),
    'sub': ParagraphStyle('sub', fontName='Helvetica-Bold', fontSize=19, leading=25, textColor=GREEN),
}

def text(s, x, y, width, style='body'):
    p = Paragraph(s, styles[style])
    _, h = p.wrap(width, H)
    assert y - h >= 40, (s[:60], y, h)
    p.drawOn(c, x, y - h)
    return y - h

def image(name, x, y, width, height):
    c.drawImage(ImageReader(str(ROOT/'assets'/name)), x, y, width=width, height=height,
                preserveAspectRatio=True, anchor='c', mask='auto')

def page(n, title, subtitle):
    c.setFillColor(white); c.rect(0,0,W,H,fill=1,stroke=0)
    c.setFillColor(GREEN); c.rect(48, H-44, 42, 5, fill=1,stroke=0)
    c.setFillColor(INK); c.setFont('Helvetica-Bold', 30); c.drawString(48,H-86,title)
    text(subtitle,48,H-104,984,'small')
    c.setStrokeColor(HexColor('#DDE5E0')); c.line(48,38,W-48,38)
    c.setFont('Helvetica',10); c.setFillColor(MUTED)
    c.drawString(48,22,'FRAVLI  /  DESIGN BLUEPRINT  /  29 NOV 2026')
    c.drawRightString(W-48,22,f'{n} / 6')

page(1,'A video review studio built around evidence','Product direction and illustrative interface - no running app or measured accuracy yet')
image('fravli-logo-concept.png',48,487,280,94)
y=text('Catch the break<br/>in the story.',48,466,300,'sub')-20
y=text('Upload a video. Review supported issues. Jump directly to the source moment and inspect the evidence.',48,y,286)-22
y=text('<b>First delivery</b><br/>Foxelli microdramas: character consistency, continuity and visual defects, including an explicitly validated lip-sync check.',48,y,286)-18
y=text('<b>Product expansion</b><br/>Creator accounts, a library and coaching. Reversible AI editing comes later.',48,y,286)
image('fravli-studio-concept.png',358,128,674,422)
text('Concept only: illustrative footage and findings. White-first studio, dark-mode option, collapsible navigation, portrait/landscape canvas, timeline and right-hand evidence inspector.',358,107,674,'small')
c.showPage()

page(2,'The container topology','Illustrated inventory; internal protocols and permissions are defined in the architecture contract')
image('fravli-architecture.png',130,54,820,547)
c.showPage()

page(3,'From upload to inspectable findings','The arrows below show logical order, not direct worker-to-worker calls')
image('fravli-review-flow.png',100,140,880,451)
text('Workers claim and complete stages through the orchestrator. The API and orchestrator own separate schemas; the AI gateway is the only model-call boundary. Exact request contracts, scoped access and provider-file cleanup are specified in documents/02-ARCHITECTURE.md.',48,125,984)
c.showPage()

page(4,'Separate services, clear ownership','10 persistent containers; evaluation and migrations run on demand; local inference is optional')
left=[
 ('gateway','Caddy is the only public entry. Routes / to marketing, /studio/* to studio and /api/* to the product API.'),
 ('marketing + studio','Two independent Next.js apps. Share brand tokens, keep route assets separate. Studio base path is fixed at build time.'),
 ('api','Owns sessions, assets and published findings in the product schema. Streams authorized uploads and playback.'),
 ('orchestrator','Owns workflow schema, stage leases, checkpoints, cancellation and budget reservations. Durable outboxes bridge service boundaries.'),
]
right=[
 ('media-worker + review-worker','Media extracts source-aligned evidence. Review compares, verifies and deduplicates. Workers claim bounded stages; neither has database credentials.'),
 ('ai-gateway','Owns provider SDKs and keys, capability checks and normalized usage. Cloud and local routes are explicit; no silent cloud fallback.'),
 ('media-store + db','Private immutable object API backed by disk; only media-store mounts media. One Postgres server, separately owned schemas and roles.'),
 ('Failure and recovery','Leases, fencing, atomic manifests and idempotent publication survive restarts. Unknown provider charges stay reserved until reconciled.'),
]
for items,x in [(left,48),(right,558)]:
    y=565
    for title,body in items:
        y=text(title,x,y,468,'sub')-8
        y=text(body,x,y,468)-22
text('Design tradeoff: service separation adds contract, internal-authentication and operations work. This is a single-VM demo topology, not a high-availability claim. The media HTTP service requires tested streaming, Range, deletion and backup behavior.',48,96,984,'small')
c.showPage()

page(5,'Local first. Then release to GCP.','The commands below are planned contracts; Compose files and application services have not been implemented')
y=text('Local Docker Desktop',48,566,465,'sub')-12
y=text('Provisional starting envelope: 4 CPU cores, 12-16 GB allocated RAM and 30 GB free disk. Measure with one active review; model weights are additional.',48,y,465)-16
commands=[
'cp .env.example .env',
'docker compose -p fravli up -d --build db media-store',
'docker compose -p fravli exec -T db pg_isready -U fravli',
'docker compose -p fravli run --rm migrate',
'docker compose -p fravli up -d --build ' + chr(92),
'  orchestrator ai-gateway media-worker review-worker ' + chr(92),
'  api marketing studio gateway',
]
c.setFillColor(HexColor('#F1F6F3'));c.roundRect(48,y-137,470,145,10,fill=1,stroke=0)
c.setFont('Courier',10.1);c.setFillColor(INK)
for i,line in enumerate(commands):c.drawString(60,y-13-i*17,line)
y=y-158
y=text('Wait for database readiness before migration. Generate credentials and configure a review profile first. Full planned commands and diagnostics live in documents/07-OPERATIONS.md.',48,y,470,'small')-18
y=text('Marketing: localhost:18730<br/>Studio: localhost:18730/studio/new<br/>Only this project is stopped by Compose.',48,y,465)-18
text('Test clean setup, live upload, recovery after service restarts, private media access and accurate seeking. Fixture mode is clearly labelled and never counted as model accuracy.',48,y,465)
y=text('GCP release path',558,566,470,'sub')-12
y=text('Choose project, region, domain and budget. Test local platform builds plus the AMD64 release. Deploy tested image digests from Artifact Registry to a dedicated VM with separate data, secrets and backups.',558,y,470)-16
y=text('Initial sizing hypothesis: 4 vCPU, 16 GB RAM and 50-100 GB data disk. No resources are provisioned. Verify HTTPS, migrations, real external review, restore and rollback before handoff.',558,y,470)-22
y=text('Inference and evaluation',558,y,470,'sub')-10
y=text('Provider-switchable review profiles. Current candidate: paid Gemini 3.8 Flash; optional targeted Pro verification. Verify access and current pricing before use. Local vision remains a separately tested profile.',558,y,470)-14
y=text('Proposed limits: $0.50/review target, $2 admission ceiling, $30 initial experiments. These are unmeasured and are not spending authorization.',558,y,470)-14
text('Measure one-to-one issue recall, false or duplicate notes, timing, coverage, latency and all call costs. Three Foxelli examples are missing; accuracy is unknown.',558,y,470)
c.showPage()

page(6,'One milestone. Four coordinated roles.','Design is reviewable now. No implementation milestone is complete or approved.')
roles=[('Master / integration','Owns contracts, shared configuration, integration and the nine-step rhythm.'),('Product builder','Builds studio and review services as one working upload-to-result slice.'),('Marketing builder','Builds the public site in its own container and iterates with Mo.'),('Independent reviewer','Tests contracts, recovery, privacy, accessibility and benchmark integrity.')]
y=565
for title,body in roles:
    y=text(title,48,y,470,'sub')-6;y=text(body,48,y,470)-18
y=text('Manual approval is part of the rhythm',48,y,470,'sub')-8
text('1 Audit  2 Align  3 Build  4 Review  5 Test  6 Cross-cutting audit  7 Manual-test handoff  8 Mo approves  9 Close/tag.<br/><br/>Steps 1-6 run autonomously within scope. Do not close a milestone from green tests alone.',48,y,470)
y=text('Delivery sequence',558,565,470,'sub')-12
for title,body in [
('M0 - Design','Agree contracts and evidence plan; record missing inputs.'),
('M1 - Working slice','All ten services, marketing, studio, upload, baseline and restart recovery.'),
('M2 / M3 - Quality and handoff','Evaluate on real notes, improve evidence review, then validate the hosted release.'),
('M4 / M5 - Creator product','Accounts, persistent library and coaching; assisted editing later.')]:
    y=text(f'<b>{title}</b><br/>{body}',558,y,470)-15
y=text('Connections needed',558,y,470,'sub')-8
y=text('Foxelli samples + notes; model access and spend limit; later GCP project/domain. These enable real evaluation and deployment. The larger roadmap is not promised within the brief\'s three-day target.',558,y,470)-12
text('Living source: github.com/syedmouaazfarrukh/fravli<br/>Update README, service contracts, visual assets, this PDF and DECISIONS when architecture changes.',558,y,470,'small')
c.linkURL('https://github.com/syedmouaazfarrukh/fravli',(558,45,1028,105),relative=0)
c.save()
print(DEST)
