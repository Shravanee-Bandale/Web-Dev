"""NeuroScope 3D — single-file website (frontend + backend).

Run:  pip install fastapi "uvicorn[standard]" python-multipart
      uvicorn main:app --reload
Open: http://127.0.0.1:8000
"""
import uuid
from pathlib import Path

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse

UPLOAD_DIR = Path(__file__).parent / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

app = FastAPI(title="NeuroScope 3D")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


@app.get("/", response_class=HTMLResponse)
def website():
    return HTMLResponse(INDEX_HTML)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/api/cases")
async def upload_case(
    t1: UploadFile = File(...),
    t1gd: UploadFile = File(...),
    t2: UploadFile = File(...),
    flair: UploadFile = File(...),
):
    files = {"t1": t1, "t1gd": t1gd, "t2": t2, "flair": flair}

    for name, file in files.items():
        if not (file.filename or "").lower().endswith((".nii", ".nii.gz")):
            raise HTTPException(status_code=400, detail=f"{name}: expected a NIfTI file (.nii or .nii.gz)")

    case_id = "CASE-" + uuid.uuid4().hex[:8].upper()
    case_dir = UPLOAD_DIR / case_id
    case_dir.mkdir(parents=True, exist_ok=True)

    saved = {}
    for name, file in files.items():
        suffix = ".nii.gz" if (file.filename or "").lower().endswith(".gz") else ".nii"
        size = 0
        with open(case_dir / f"{name}{suffix}", "wb") as out:
            while chunk := await file.read(1024 * 1024):
                out.write(chunk)
                size += len(chunk)
        if size == 0:
            raise HTTPException(status_code=400, detail=f"{name}: file is empty")
        saved[name] = {"filename": file.filename, "bytes": size}

    return {"message": "Four MRI files received", "case_id": case_id, "sequences": list(files.keys()), "files": saved}


# ===================== FRONTEND (served at /) =====================
INDEX_HTML = r'''
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>NeuroScope 3D | Clinical Workstation</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
:root{--bg:#080b12;--panel:#111722;--border:#252e3b;--cyan:#22d3ee;--muted:#7890af;--text:#f1f5f9}
body{font-family:Arial,sans-serif;background:var(--bg);color:var(--text)}
button,input{font:inherit}button{cursor:pointer}
.app{display:flex;min-height:100vh}
.sidebar{width:250px;background:#0a0e16;border-right:1px solid #202936;padding:20px 12px;display:flex;flex-direction:column;flex-shrink:0}
.brand{display:flex;align-items:center;gap:12px;padding:5px 8px 26px;border-bottom:1px solid #202936}
.logo{height:42px;width:42px;border:1px solid #15566a;border-radius:50%;display:grid;place-items:center;color:var(--cyan);font-size:24px}
.brand h2{font-size:17px}.brand small{display:block;color:var(--cyan);font-size:9px;letter-spacing:3px;margin-top:5px}
.label{font-size:10px;color:#607997;letter-spacing:2px;margin:27px 13px 12px}
.nav button{width:100%;display:flex;align-items:center;gap:13px;padding:14px;border:1px solid transparent;border-radius:12px;background:none;color:#8398b5;text-align:left;margin:3px 0}
.nav button:hover,.nav button.active{background:#102027;color:#d9faff;border-color:#1d4855}
.demo{margin-top:auto;border:1px solid #423513;background:#17150e;padding:14px;border-radius:12px;font-size:12px;color:#a0b1c7;line-height:1.7}
.demo b{display:block;color:#facc15;font-size:10px;letter-spacing:1px}
main{flex:1;min-width:0}
.topbar{height:78px;display:flex;align-items:center;justify-content:space-between;padding:0 28px;border-bottom:1px solid #202936}
.crumb{color:#8fa3be;font-size:13px}.crumb strong{color:#e2e8f0;font-weight:500}
.topright{display:flex;align-items:center;gap:18px}
.status{border:1px solid #174638;color:#55e6bc;padding:9px 13px;border-radius:24px;font-size:10px;letter-spacing:1px}
.status:before{content:"●";margin-right:7px;color:#00d6a5}
.btn{border:1px solid transparent;border-radius:10px;padding:11px 15px;font-weight:600}
.primary{background:var(--cyan);color:#03131a}
.secondary{background:#171f2c;color:#c9d5e5;border-color:#2c394b}
.content{max-width:1700px;padding:35px;margin:auto}
.heading{display:flex;justify-content:space-between;align-items:center;gap:20px;padding-bottom:30px;border-bottom:1px solid #202936}
.eyebrow{font-size:10px;letter-spacing:2px;color:var(--cyan)}
h1{font-size:34px;margin:13px 0}
.heading p{color:#7890af;line-height:1.7;max-width:800px}
.notice{margin:28px 0;background:#17150e;border:1px solid #423513;color:#e9ce77;padding:17px;border-radius:13px;font-size:13px;line-height:1.6}
.notice strong{color:#ffdf62}
.stats{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:15px;margin-bottom:28px}
.card,.stat{background:var(--panel);border:1px solid var(--border);border-radius:17px;padding:22px;min-width:0}
.stat-top{display:flex;justify-content:space-between;gap:8px;color:#7890af;font-size:10px;letter-spacing:1.4px}
.stat-icon{background:#102a36;color:var(--cyan);padding:12px;border-radius:12px}
.stat strong{display:block;font-size:29px;margin:24px 0 7px}
.stat p{font-size:12px;color:#7188a8;line-height:1.5}
.dashgrid{display:grid;grid-template-columns:1.8fr 1fr;gap:22px;margin-bottom:25px}
.hero{position:relative;overflow:hidden;min-height:270px;background:radial-gradient(ellipse at 80% 40%,#173145,#111722 65%)}
.kicker{font-size:10px;color:var(--cyan);letter-spacing:1.7px}
.hero h2{font-size:27px;margin:25px 0 12px;max-width:470px}
.hero p{color:#8399b8;line-height:1.7;max-width:450px;margin-bottom:20px}
.brain-watermark{position:absolute;right:15px;top:55px;font-size:125px;color:#35cce0;opacity:.12}
.card h3{font-size:17px;margin-bottom:18px}
.quick{display:flex;align-items:center;gap:12px;width:100%;padding:14px;background:#141c29;border:1px solid #273242;color:#dce6f3;border-radius:11px;margin-top:10px;text-align:left}
.quick:hover{border-color:#2e6978}
.quick span{flex:1}.quick b,.quick small{display:block}.quick b{font-size:12px}.quick small{font-size:11px;color:#7f94b0;margin-top:5px}
table{border-collapse:collapse;width:100%;text-align:left}
th{font-size:10px;letter-spacing:1px;color:#7188a8;padding:14px 10px;border-bottom:1px solid #293342}
td{padding:16px 10px;border-bottom:1px solid #202a38;color:#93a5bf;font-size:12px}
tbody tr:last-child td{border-bottom:0}
.case{color:#b6dce6}.pill{background:#112922;color:#62e2b5;padding:6px 9px;border-radius:20px;font-size:10px}
.hidden{display:none!important}
.upload-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:15px;margin-top:20px}
.upload-card{background:#0e1520;border:1px solid #293547;border-radius:14px;padding:18px}
.upload-card h3{margin:15px 0 6px;font-size:20px}
.upload-card p{font-size:12px;color:#8296b3;margin-bottom:16px}
.drop{width:100%;padding:25px 10px;border:1px dashed #3b4a60;background:#111b29;color:#8ca2bf;border-radius:12px}
.drop strong{display:block;color:#d4e0ef;margin:8px}
.file-name{font-size:11px;color:#5eead4;overflow-wrap:anywhere}
.upload-actions{display:flex;justify-content:space-between;align-items:center;gap:12px;margin-top:22px;flex-wrap:wrap}
.viewer-grid{display:grid;grid-template-columns:1.6fr 1fr;gap:18px}
.brain-view{height:360px;background:radial-gradient(ellipse,#142638,#0b111a);border:1px solid #253447;border-radius:13px;display:grid;place-items:center;margin:16px 0;overflow:hidden}
.brain-view svg{width:min(100%,400px);height:100%}
.region{padding:16px 0;border-bottom:1px solid #263244}
.region:last-child{border:0}
.region label{display:flex;justify-content:space-between;align-items:center;font-size:12px;margin-bottom:12px}
.region input{width:100%;accent-color:var(--cyan)}
.slices{display:grid;grid-template-columns:repeat(3,1fr);gap:15px;margin-top:18px}
.slice{height:180px;margin:12px 0;border-radius:10px;background:radial-gradient(ellipse,#24364b,#0a111b);display:grid;place-items:center;position:relative;overflow:hidden}
.slice-shape{display:none}
.anatomy-placeholder{position:absolute;inset:4% 5%;width:90%;height:92%;z-index:1;overflow:visible;filter:drop-shadow(0 0 12px #b9d7ff12);pointer-events:none}
.anatomy-placeholder .brain-outline{fill:url(#mriGray);stroke:#b8c9dc;stroke-width:1.2}
.anatomy-placeholder .sulci{fill:none;stroke:#1a2534;stroke-width:3.2;stroke-linecap:round;stroke-linejoin:round;opacity:.94}
.anatomy-placeholder .sulci-light{fill:none;stroke:#d8e3f0;stroke-width:1.15;stroke-linecap:round;opacity:.55}
.anatomy-placeholder .deep{fill:#111c2a;stroke:#8195aa;stroke-width:1.1}
.anatomy-placeholder .midline{fill:none;stroke:#dce7f3;stroke-width:1.7;opacity:.8}
.slice:has(.anatomy-placeholder)::before{z-index:2;opacity:.8}
.slice:has(.anatomy-placeholder)::after{z-index:2;opacity:.8}
.slice:after{content:"";position:absolute;width:100%;height:1px;background:#9fb1c455}
.slice:before{content:"";position:absolute;width:1px;height:100%;background:#9fb1c455}
.measurements{display:grid;grid-template-columns:repeat(3,1fr);gap:15px}
.region-number{font-size:29px;font-weight:bold;margin:15px 0}
.warning{background:#17150e;border:1px solid #423513;color:#e9ce77;padding:13px;border-radius:10px;font-size:11px;line-height:1.6;margin-top:18px}
footer{display:flex;justify-content:space-between;gap:10px;margin-top:30px;padding-top:18px;border-top:1px solid #202936;color:#566d89;font-size:10px;letter-spacing:1px}
@media(max-width:1100px){.sidebar{width:205px}.stats{grid-template-columns:repeat(2,1fr)}.dashgrid{grid-template-columns:1fr}.content{padding:24px}.viewer-grid{grid-template-columns:1fr}}
@media(max-width:700px){.sidebar{width:66px;padding:15px 7px}.brand{padding:0 4px 20px}.brand>div:last-child,.label,.nav button span,.demo{display:none}.nav button{justify-content:center;padding:13px 5px}.topbar{padding:0 12px;height:65px}.status{display:none}.content{padding:20px 13px}.heading{align-items:flex-start}.heading h1{font-size:27px}.heading p{font-size:13px}.heading>.btn{display:none}.stats{gap:9px}.stat,.card{padding:14px}.stat strong{font-size:24px}.stat-top{font-size:8px}.upload-grid,.measurements,.slices{grid-template-columns:1fr}.viewer-grid{grid-template-columns:1fr}.brain-view{height:280px}table{min-width:600px}.table-scroll{overflow:auto}footer{flex-direction:column}}

/* ===== Dashboard motion design ===== */
#Dashboard{position:relative;isolation:isolate}
#Dashboard::before{
 content:"";position:absolute;z-index:-2;inset:-35px -28px 0;pointer-events:none;
 background:
 radial-gradient(ellipse at 12% 8%,rgba(34,211,238,.10),transparent 36%),
 radial-gradient(ellipse at 88% 18%,rgba(99,102,241,.12),transparent 34%),
 radial-gradient(ellipse at 56% 68%,rgba(14,165,233,.07),transparent 42%);
 animation:dashboardGlow 16s ease-in-out infinite alternate;
}
#Dashboard::after{
 content:"";position:absolute;z-index:-1;inset:-30px -28px 0;pointer-events:none;opacity:.22;
 background-image:radial-gradient(circle,rgba(125,211,252,.7) 1px,transparent 1.6px);
 background-size:42px 42px;
 mask-image:linear-gradient(to bottom,black,transparent 78%);
 animation:particleDrift 32s linear infinite;
}
@keyframes dashboardGlow{
 0%{transform:translate3d(-1%,0,0) scale(1);filter:hue-rotate(0deg)}
 50%{transform:translate3d(1.2%,1%,0) scale(1.025);filter:hue-rotate(12deg)}
 100%{transform:translate3d(0,-1%,0) scale(1.04);filter:hue-rotate(-8deg)}
}
@keyframes particleDrift{from{background-position:0 0}to{background-position:84px 126px}}
#Dashboard .heading{animation:fadeUp .7s ease both}
#Dashboard .notice{animation:fadeUp .75s .06s ease both}
#Dashboard .stat{animation:fadeUp .7s ease both;transition:transform .35s ease,border-color .35s ease,box-shadow .35s ease}
#Dashboard .stat:nth-child(2){animation-delay:.07s}
#Dashboard .stat:nth-child(3){animation-delay:.14s}
#Dashboard .stat:nth-child(4){animation-delay:.21s}
#Dashboard .stat:hover{transform:translateY(-5px);border-color:#2c7181;box-shadow:0 12px 34px rgba(34,211,238,.08)}
#Dashboard .hero{background:linear-gradient(115deg,rgba(17,23,34,.96),rgba(14,45,61,.94),rgba(25,25,58,.92));background-size:220% 220%;animation:heroFlow 12s ease infinite}
#Dashboard .hero::before{
 content:"";position:absolute;pointer-events:none;width:250px;height:250px;right:4%;top:4%;
 border:1px solid rgba(34,211,238,.18);border-radius:50%;
 box-shadow:0 0 0 25px rgba(34,211,238,.025),0 0 0 50px rgba(34,211,238,.02);
 animation:orbitPulse 7s ease-in-out infinite;
}
#Dashboard .brain-watermark{animation:brainFloat 6s ease-in-out infinite;filter:drop-shadow(0 0 22px rgba(34,211,238,.18))}
#Dashboard .quick{transition:transform .3s ease,border-color .3s ease,background .3s ease,box-shadow .3s ease}
#Dashboard .quick:hover{transform:translateX(5px);background:#152535;box-shadow:0 8px 24px rgba(34,211,238,.06)}
#Dashboard .card:not(.hero){transition:border-color .3s ease,box-shadow .3s ease}
#Dashboard .card:not(.hero):hover{border-color:#31465c;box-shadow:0 10px 30px rgba(0,0,0,.12)}
@keyframes heroFlow{0%,100%{background-position:0% 50%}50%{background-position:100% 50%}}
@keyframes orbitPulse{0%,100%{transform:scale(.94) rotate(0deg);opacity:.45}50%{transform:scale(1.06) rotate(12deg);opacity:.9}}
@keyframes brainFloat{0%,100%{transform:translateY(0) rotate(-3deg)}50%{transform:translateY(-11px) rotate(3deg)}}
@keyframes fadeUp{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:translateY(0)}}
.page:not(.hidden){animation:pageEnter .42s cubic-bezier(.2,.75,.25,1) both}
@keyframes pageEnter{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:translateY(0)}}
@media(prefers-reduced-motion:reduce){
 #Dashboard::before,#Dashboard::after,#Dashboard .hero,#Dashboard .brain-watermark,
 #Dashboard .stat,.page:not(.hidden){animation:none!important}
 #Dashboard .stat,#Dashboard .quick,#Dashboard .card{transition:none!important}
}


/* Interactive 3D brain viewer */
.brain-view{position:relative;display:block!important;background:radial-gradient(ellipse at 50% 44%,#142b3e 0%,#0b111a 68%);touch-action:none}
#brain3dCanvas{position:absolute;inset:0;width:100%;height:100%;cursor:grab}
#brain3dCanvas:active{cursor:grabbing}
#brain3dCanvas canvas{display:block;width:100%;height:100%;outline:none}
.brain-hint{position:absolute;bottom:12px;left:0;right:0;text-align:center;color:#7890af;font-size:9px;letter-spacing:1.5px;pointer-events:none}
.brain-controls{display:flex;gap:9px;flex-wrap:wrap;margin-top:-5px}
.brain-controls .btn{font-size:11px;padding:9px 11px}
@media(max-width:700px){.brain-controls .btn{flex:1}}


/* Additional hackathon demo upgrades */
.validation-list{display:grid;gap:9px;margin-top:18px}
.validation-item{display:flex;align-items:flex-start;gap:10px;padding:12px 13px;border:1px solid #273547;background:#101925;border-radius:10px;color:#a9bad0;font-size:12px;line-height:1.5}
.validation-item .v-icon{font-size:15px;min-width:18px}
.validation-item.pass{border-color:#185846;background:#0d211e}
.validation-item.warn{border-color:#5a4720;background:#211b10}
.validation-item.fail{border-color:#65343e;background:#241319}
.validation-summary{margin-top:13px;font-size:12px;color:var(--muted);line-height:1.6}
.analysis-overlay{position:fixed;inset:0;z-index:9999;display:none;align-items:center;justify-content:center;padding:18px;background:rgba(3,7,13,.82);backdrop-filter:blur(10px)}
.analysis-overlay.open{display:flex;animation:fadeUp .25s ease both}
.analysis-modal{width:min(520px,100%);padding:28px;border:1px solid #285065;border-radius:20px;background:linear-gradient(145deg,#111c2a,#0b111b);box-shadow:0 25px 90px #0009}
.analysis-orb{width:72px;height:72px;margin:0 auto 20px;border:1px solid #28677b;border-radius:50%;display:grid;place-items:center;color:var(--cyan);font-size:27px;box-shadow:0 0 0 10px #22d3ee0a,0 0 34px #22d3ee19;animation:analysisPulse 2s ease-in-out infinite}
.analysis-modal h2{text-align:center;font-size:23px;margin-bottom:9px}
.analysis-modal>p{text-align:center;color:var(--muted);font-size:12px;line-height:1.7}
.analysis-steps{display:grid;gap:11px;margin:24px 0}
.analysis-step{display:flex;align-items:center;gap:11px;color:#7188a8;font-size:12px}
.analysis-step .step-dot{width:22px;height:22px;border:1px solid #314257;border-radius:50%;display:grid;place-items:center;font-size:10px}
.analysis-step.active{color:#d7f9ff}.analysis-step.active .step-dot{color:var(--cyan);border-color:var(--cyan);box-shadow:0 0 14px #22d3ee24}
.analysis-step.done{color:#65e8bd}.analysis-step.done .step-dot{border-color:#238565}
.progress-track{height:7px;border-radius:20px;background:#1b2939;overflow:hidden;margin:18px 0 9px}
.progress-fill{height:100%;width:0;background:linear-gradient(90deg,#22d3ee,#818cf8);border-radius:20px;transition:width .35s ease}
.analysis-meta{display:flex;justify-content:space-between;color:#8296b3;font-size:10px;letter-spacing:.5px}
.analysis-disclaimer{margin-top:17px;padding:11px;border:1px solid #59471e;background:#211b10;color:#e8d18a;border-radius:10px;font-size:11px;line-height:1.6}
.slice-navigator{margin-top:18px;padding:16px;border:1px solid #273547;background:#101722;border-radius:13px}
.slice-nav-top{display:flex;justify-content:space-between;gap:10px;align-items:center;flex-wrap:wrap}
.slice-nav-top strong{font-size:13px}
.slice-nav-top span{color:var(--cyan);font-size:11px;font-family:monospace}
.slice-navigator input[type=range]{width:100%;margin:16px 0 8px;accent-color:var(--cyan)}
.slice-navigator p{color:var(--muted);font-size:11px;line-height:1.6}
.slice{cursor:crosshair;transition:border-color .2s ease}
.slice.active-slice{border:1px solid #22d3ee;box-shadow:inset 0 0 0 1px #22d3ee24}
.slice .crosshair-h,.slice .crosshair-v{position:absolute;background:#22d3eeaa;pointer-events:none;z-index:2}
.slice .crosshair-h{height:1px;width:100%;left:0;top:50%}
.slice .crosshair-v{width:1px;height:100%;left:50%;top:0}
.uncertainty-toggle{display:flex;align-items:center;gap:9px;margin-top:14px;color:#c2d0e2;font-size:12px}
.uncertainty-toggle input{accent-color:#f59e0b}
.uncertainty-legend{display:none;margin-top:12px;padding:12px;border:1px solid #5b4425;background:#211b12;border-radius:10px;color:#e9d2a1;font-size:11px;line-height:1.6}
.uncertainty-legend.visible{display:block}
.uncertainty-blob{position:absolute;width:82px;height:70px;left:59%;top:39%;border-radius:50%;pointer-events:none;opacity:0;filter:blur(9px);background:radial-gradient(circle,#fb7185cc 0%,#f59e0b99 42%,#facc1533 70%,transparent 76%);transition:opacity .35s ease}
.uncertainty-blob.visible{opacity:.85}
@keyframes analysisPulse{0%,100%{transform:scale(.96);box-shadow:0 0 0 8px #22d3ee08,0 0 28px #22d3ee17}50%{transform:scale(1.04);box-shadow:0 0 0 14px #22d3ee06,0 0 42px #22d3ee2a}}
@media(prefers-reduced-motion:reduce){.analysis-orb{animation:none!important}.analysis-overlay.open{animation:none!important}}


/* Smooth, polished page scrolling */
html{scroll-behavior:smooth;scroll-padding-top:84px}
body{overscroll-behavior-y:contain;scrollbar-width:thin;scrollbar-color:#2d8195 #0a111b}
*{scrollbar-width:thin;scrollbar-color:#2d8195 #0a111b}
::-webkit-scrollbar{width:10px;height:10px}
::-webkit-scrollbar-track{background:#0a111b;border-radius:20px}
::-webkit-scrollbar-thumb{background:linear-gradient(180deg,#22d3ee,#4564a5);border:2px solid #0a111b;border-radius:20px;min-height:34px}
::-webkit-scrollbar-thumb:hover{background:linear-gradient(180deg,#67e8f9,#818cf8)}
::-webkit-scrollbar-corner{background:#0a111b}
.page{scroll-margin-top:80px}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto!important}*,*::before,*::after{scroll-behavior:auto!important;animation-duration:.01ms!important;transition-duration:.01ms!important}}


/* Premium overview brain illustration — scoped to dashboard only */
#Dashboard .hero{isolation:isolate}
#Dashboard .brain-watermark{position:absolute;right:-4px;top:13px;width:min(46%,360px);height:250px;opacity:1;color:transparent;pointer-events:none;z-index:0;filter:drop-shadow(0 16px 28px rgba(34,211,238,.13));}
#Dashboard .overview-brain-art{width:100%;height:100%;overflow:visible;opacity:.94;}
#Dashboard .brain-art-float{transform-origin:175px 132px;animation:overviewBrainFloat 7s ease-in-out infinite;}
#Dashboard .hero h2,#Dashboard .hero p,#Dashboard .hero .kicker,#Dashboard .hero button{position:relative;z-index:1}
#Dashboard .hero h2,#Dashboard .hero p{ text-shadow:0 2px 14px rgba(5,12,22,.45);}
#Dashboard .hero::after{content:"";position:absolute;inset:0;pointer-events:none;z-index:0;background:linear-gradient(90deg,rgba(12,18,29,.22) 0%,rgba(12,18,29,.1) 42%,transparent 100%)}
@keyframes overviewBrainFloat{0%,100%{transform:translateY(0) rotate(-1deg)}50%{transform:translateY(-7px) rotate(1deg)}}
@media(max-width:700px){#Dashboard .brain-watermark{right:-20px;top:25px;width:55%;height:190px;opacity:.68}#Dashboard .hero h2,#Dashboard .hero p{max-width:70%}}
@media(prefers-reduced-motion:reduce){#Dashboard .brain-art-float{animation:none!important}}


/* Premium interactive overview brain: actual Three.js canvas, HUD and scan effects */
#Dashboard .hero{min-height:238px;position:relative;overflow:hidden}
#Dashboard .brain-watermark{position:absolute;right:0;top:-4px;width:min(48%,410px);height:270px;opacity:1;color:transparent;pointer-events:auto;z-index:0;filter:drop-shadow(0 18px 34px rgba(34,211,238,.16));animation:none}
#overviewBrainCanvas{position:absolute;inset:0;width:100%;height:100%;cursor:grab;touch-action:pan-y}
#overviewBrainCanvas:active{cursor:grabbing}
#overviewBrainCanvas canvas{display:block;width:100%;height:100%;outline:none}
#Dashboard .brain-hud{position:absolute;z-index:2;pointer-events:none;font:9px/1.4 ui-monospace,SFMono-Regular,Menlo,monospace;letter-spacing:1.3px;color:#83b9cd;text-shadow:0 1px 8px #06111c;white-space:nowrap}
#Dashboard .hud-top{top:16px;right:18px}
#Dashboard .hud-bottom{bottom:12px;right:18px;display:flex;gap:10px;align-items:center;color:#7192ad}
#Dashboard .hud-bottom b{font-weight:600;color:#57e2ee;border:1px solid #2a7184;background:#0b1b29c9;border-radius:4px;padding:4px 6px}
#Dashboard .hud-live{display:inline-block;width:6px;height:6px;border-radius:50%;background:#4ef3c1;margin-right:6px;box-shadow:0 0 9px #4ef3c1;animation:livePulse 1.8s infinite}
#Dashboard .brain-callout{position:absolute;right:20px;top:52%;z-index:2;display:flex;align-items:center;gap:6px;color:#c3e8f1;font:8px ui-monospace,monospace;letter-spacing:1px;pointer-events:none;opacity:.8}
#Dashboard .brain-callout i{display:block;width:25px;height:1px;background:linear-gradient(90deg,transparent,#55dbe9)}
#Dashboard .brain-scanline{position:absolute;inset:18% 7%;border-top:1px solid #5be3f01b;border-bottom:1px solid #5be3f012;pointer-events:none;opacity:.65}
#Dashboard .brain-watermark::before{content:"";position:absolute;z-index:0;width:220px;height:220px;left:50%;top:48%;transform:translate(-50%,-50%);border:1px solid #48c8e51d;border-radius:50%;box-shadow:0 0 0 18px #22d3ee08,0 0 0 38px #22d3ee05,0 0 48px #22d3ee0b;pointer-events:none}
#Dashboard .hero h2,#Dashboard .hero p,#Dashboard .hero .kicker,#Dashboard .hero button{position:relative;z-index:3;max-width:54%}
#Dashboard .hero h2{font-size:clamp(20px,2vw,27px);line-height:1.2;max-width:53%}
#Dashboard .hero p{max-width:49%;line-height:1.7}
#Dashboard .hero::after{z-index:1;background:linear-gradient(90deg,rgba(12,18,29,.28) 0%,rgba(12,18,29,.12) 38%,transparent 69%)}
@keyframes livePulse{0%,100%{opacity:1;box-shadow:0 0 9px #4ef3c1}50%{opacity:.45;box-shadow:0 0 2px #4ef3c1}}
@media(max-width:700px){#Dashboard .brain-watermark{right:-24px;top:24px;width:65%;height:210px;opacity:.78}#Dashboard .hero h2,#Dashboard .hero p{max-width:62%}#Dashboard .brain-hud{font-size:7px}#Dashboard .brain-callout{display:none}}
@media(prefers-reduced-motion:reduce){#Dashboard .hud-live{animation:none!important}}


/* NeuroScope feature pack: actual local NIfTI viewing + presentation controls */
.real-slice-canvas{display:none;width:100%;height:100%;object-fit:contain;image-rendering:auto;background:#02050a;border-radius:10px}
.slice.has-real-data .real-slice-canvas{display:block;position:absolute;inset:0}
.slice.has-real-data .slice-shape,.slice.has-real-data .crosshair-h,.slice.has-real-data .crosshair-v{display:none}
.slice.has-real-data{overflow:hidden;background:#02050a;min-height:220px}
.viewer-toolbar{display:flex;flex-wrap:wrap;align-items:center;gap:9px;margin:12px 0}
.viewer-toolbar .btn{font-size:11px}
.feature-panel{margin-top:18px;padding:17px;border:1px solid var(--border);border-radius:14px;background:linear-gradient(135deg,#111a27,#0b111a)}
.feature-panel h3{margin-bottom:10px}
.feature-panel p,.feature-panel li{font-size:12px;color:var(--muted);line-height:1.7}
.feature-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;margin-top:16px}
.feature-stat{padding:14px;border:1px solid var(--border);border-radius:12px;background:#0b121d}
.feature-stat .label{font-size:10px;letter-spacing:1px;color:var(--muted)}
.feature-stat .value{font-size:22px;font-weight:700;color:var(--cyan);margin-top:7px;overflow-wrap:anywhere}
.feature-stat .sub{font-size:10px;color:var(--muted);margin-top:4px}
.mask-upload{margin-top:14px;padding:14px;border:1px dashed #36526a;border-radius:12px;background:#0b131f}
.mask-upload input{max-width:100%;font-size:11px;color:var(--muted);margin-top:10px}
.mask-upload label{font-size:12px;font-weight:700}
.orientation-cube{position:absolute;right:14px;top:14px;width:56px;height:56px;display:grid;place-items:center;border:1px solid #2b6a7d;border-radius:12px;background:#07111dd9;color:#a5f3fc;font-size:10px;line-height:1.35;text-align:center;box-shadow:0 0 24px #22d3ee14;z-index:5}
.cinematic-mode .sidebar,.cinematic-mode .topbar{display:none!important}
.cinematic-mode main{margin:0!important;width:100%!important}
.cinematic-mode .content{max-width:none;padding:18px 2vw}
.cinematic-mode #MRI\ Viewer .brain-view{height:min(68vh,760px)}
.cinematic-mode .page{max-width:none}
.cinematic-mode .heading h1{font-size:32px}
.compare-row{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:14px}
.compare-box{padding:14px;border:1px solid var(--border);border-radius:12px;background:#0b121d}
.compare-box h4{font-size:12px;margin-bottom:8px}
.compare-box input{max-width:100%;font-size:11px;color:var(--muted)}
@media(max-width:760px){.feature-grid,.compare-row{grid-template-columns:1fr}.real-slice-canvas{min-height:180px}}



/* ===== Futuristic medical-AI motion upgrade ===== */
:root{--neon-cyan:#35e5f5;--neon-violet:#9284ff;--glass-line:rgba(85,210,235,.19)}
.app{isolation:isolate}
.card,.feature-panel,.feature-stat,.compare-box,.validation-item{position:relative;overflow:hidden}
.card:not(.hero),.feature-panel{transition:transform .28s ease,border-color .28s ease,box-shadow .28s ease,background .28s ease}
.card:not(.hero):hover,.feature-panel:hover{border-color:rgba(53,229,245,.38);box-shadow:0 14px 36px rgba(0,0,0,.2),0 0 24px rgba(34,211,238,.045)}
.btn{transition:transform .2s ease,box-shadow .25s ease,border-color .25s ease,filter .25s ease}
.btn:hover{transform:translateY(-2px);filter:brightness(1.08);box-shadow:0 7px 22px rgba(34,211,238,.13)}
.btn:active{transform:translateY(0) scale(.985)}
.stat,.feature-stat{background-image:linear-gradient(135deg,rgba(34,211,238,.035),transparent 62%)}
.feature-stat::after{content:"";position:absolute;left:-70%;top:0;width:45%;height:100%;background:linear-gradient(100deg,transparent,rgba(92,232,255,.06),transparent);transform:skewX(-18deg);animation:cardSheen 8s ease-in-out infinite;pointer-events:none}
@keyframes cardSheen{0%,65%,100%{left:-70%}35%{left:130%}}
/* A decorative beam sits above the displayed slice; it does not alter voxel values. */
.slice{isolation:isolate;overflow:hidden}
.slice::after{content:"";position:absolute;z-index:4;left:0;right:0;top:-18%;height:2px;opacity:.78;pointer-events:none;background:linear-gradient(90deg,transparent,rgba(53,229,245,.25) 10%,#58f0ff 50%,rgba(53,229,245,.3) 90%,transparent);box-shadow:0 0 10px rgba(53,229,245,.8),0 0 28px rgba(53,229,245,.35);animation:mriScanBeam 5.8s linear infinite}
.slice::before{content:"";position:absolute;z-index:3;inset:0;pointer-events:none;opacity:.22;background:repeating-linear-gradient(to bottom,transparent 0px,transparent 5px,rgba(73,211,238,.055) 6px,transparent 7px);mix-blend-mode:screen}
@keyframes mriScanBeam{0%{top:-3%;opacity:0}8%{opacity:.8}90%{opacity:.7}100%{top:103%;opacity:0}}
.brain-view::after{content:"";position:absolute;z-index:3;left:0;right:0;top:-10%;height:2px;pointer-events:none;background:linear-gradient(90deg,transparent,#4be9ff 30%,#b3fbff 50%,#4be9ff 70%,transparent);box-shadow:0 0 12px #22d3ee,0 0 34px #22d3ee8a;opacity:.7;animation:brainScanSweep 6.5s linear infinite}
.brain-view::before{content:"";position:absolute;z-index:2;inset:0;pointer-events:none;background:linear-gradient(180deg,transparent,rgba(34,211,238,.035),transparent);animation:brainScanWash 6.5s linear infinite}
@keyframes brainScanSweep{0%{top:-4%;opacity:0}12%{opacity:.7}88%{opacity:.6}100%{top:104%;opacity:0}}
@keyframes brainScanWash{0%{transform:translateY(-100%)}100%{transform:translateY(100%)}}
/* Animated highlight is intentionally applied only to the illustrative 3D overlay. */
#brain3dCanvas canvas{filter:drop-shadow(0 0 10px rgba(35,111,255,.42)) drop-shadow(0 0 24px rgba(22,89,255,.22))}
#overviewBrainCanvas canvas{filter:drop-shadow(0 0 12px rgba(35,111,255,.46)) drop-shadow(0 0 26px rgba(22,89,255,.22))}
.analysis-modal{position:relative;overflow:hidden}
.analysis-modal::before{content:"";position:absolute;left:-20%;right:-20%;top:-35%;height:45%;pointer-events:none;background:linear-gradient(180deg,transparent,rgba(34,211,238,.07),transparent);animation:modalScan 4.2s ease-in-out infinite}
.analysis-orb{position:relative}
.analysis-orb::after{content:"";position:absolute;inset:-11px;border:1px solid rgba(53,229,245,.3);border-radius:50%;animation:orbRing 2.6s ease-out infinite}
@keyframes modalScan{0%,100%{transform:translateY(-10%)}50%{transform:translateY(250%)}}
@keyframes orbRing{0%{transform:scale(.82);opacity:.65}100%{transform:scale(1.28);opacity:0}}
.analysis-step.active .step-dot{animation:stepPing 1.1s ease-in-out infinite}
@keyframes stepPing{0%,100%{box-shadow:0 0 0 0 rgba(34,211,238,.02)}50%{box-shadow:0 0 0 6px rgba(34,211,238,.09)}}
#Dashboard .brain-hud .hud-live{animation:liveBlink 1.5s steps(2,end) infinite}
@keyframes liveBlink{50%{opacity:.25}}
@media(prefers-reduced-motion:reduce){
 .feature-stat::after,.slice::after,.brain-view::after,.brain-view::before,.analysis-modal::before,.analysis-orb::after,.analysis-step.active .step-dot,#Dashboard .brain-hud .hud-live{animation:none!important}
 .card,.feature-panel,.btn{transition:none!important}
}


/* ===== Electric-blue anatomy treatment for all three illustrative MRI slices ===== */
.slice .anatomy-placeholder{
  filter:drop-shadow(0 0 5px rgba(45,139,255,.68)) drop-shadow(0 0 15px rgba(30,105,255,.38));
  animation:sliceBrainGlow 4.8s ease-in-out infinite;
}
.slice .anatomy-placeholder .brain-outline{
  fill:url(#sliceNeonBrainFill);
  stroke:#74d9ff;
  stroke-width:1.8;
}
.slice .anatomy-placeholder .sulci{
  stroke:#1648bd;stroke-width:4.1;opacity:.98;
  filter:drop-shadow(0 0 2px rgba(30,108,255,.85));
}
.slice .anatomy-placeholder .sulci-light{
  stroke:#8eeaff;stroke-width:1.65;opacity:.9;
  filter:drop-shadow(0 0 3px rgba(57,167,255,.95));
}
.slice .anatomy-placeholder .deep{
  fill:#071a48;stroke:#45b9ff;stroke-width:1.7;
  filter:drop-shadow(0 0 4px rgba(29,111,255,.65));
}
.slice .anatomy-placeholder .midline{
  stroke:#a4f4ff;stroke-width:2;opacity:.95;filter:drop-shadow(0 0 3px #278cff);
}
.slice .anatomy-placeholder defs{pointer-events:none}
@keyframes sliceBrainGlow{0%,100%{opacity:.94;filter:drop-shadow(0 0 5px rgba(45,139,255,.58)) drop-shadow(0 0 13px rgba(30,105,255,.28))}50%{opacity:1;filter:drop-shadow(0 0 8px rgba(65,185,255,.82)) drop-shadow(0 0 21px rgba(30,105,255,.48))}}
@media(prefers-reduced-motion:reduce){.slice .anatomy-placeholder{animation:none!important}}

/* Shared gradient for the three synthetic slice illustrations only; uploaded MRI canvases are unaffected. */

</style>
</head>
<body>
<div class="app">
<aside class="sidebar">
  <div class="brand"><div class="logo">♧</div><div><h2>NeuroScope</h2><small>3D / WORKSTATION</small></div></div>
  <div class="label">WORKSPACE</div>
  <nav class="nav">
    <button class="active" data-page="Dashboard"><span>▦</span><span>Dashboard</span></button>
    <button data-page="New Scan"><span>♧</span><span>New Scan</span></button>
    <button data-page="MRI Viewer"><span>◎</span><span>MRI Viewer</span></button>
    <button data-page="Measurements"><span>▥</span><span>Measurements</span></button>
    <button data-page="Reports"><span>▤</span><span>Reports</span></button>
    <button data-page="Settings"><span>☷</span><span>Settings</span></button>
    <button data-page="About"><span>ⓘ</span><span>About</span></button>
  </nav>
  <div class="demo"><b>⚡ DEMO MODE</b>No clinical data leaves this browser.</div>
</aside>
<main>
<header class="topbar"><div class="crumb">NeuroScope　›　<strong id="breadcrumb">Clinical dashboard</strong></div><div class="topright"><span class="status">DEMO READY</span><button class="btn primary" onclick="showPage('New Scan')">♧ New scan</button></div></header>
<div class="content">
<section class="page" id="Dashboard">
  <div class="heading"><div><div class="eyebrow">NEUROSCOPE 3D / WORKSPACE OVERVIEW</div><h1>Clinical summary</h1><p>Review illustrative multimodal cases, launch a new scan workflow, and inspect volumetric regions in one focused workstation.</p></div><button class="btn primary" onclick="showPage('New Scan')">＋ Start new scan</button></div>
  <div class="notice">ⓘ　<strong>DEMO MODE</strong> — These illustrative results were not generated by the real AI model. This workstation is for research and education only.</div>
  <div class="stats">
    <div class="stat"><div class="stat-top">DEMO CASES <span class="stat-icon">▣</span></div><strong>03</strong><p>Local illustrative records</p></div>
    <div class="stat"><div class="stat-top">ANALYSES READY <span class="stat-icon">◎</span></div><strong>03</strong><p>No backend connection</p></div>
    <div class="stat"><div class="stat-top">REPORTS AVAILABLE <span class="stat-icon">▤</span></div><strong>03</strong><p>Downloadable demo sheets</p></div>
    <div class="stat"><div class="stat-top">SYSTEM STATUS <span class="stat-icon">♢</span></div><strong>Local</strong><p>Frontend-only workstation</p></div>
  </div>
  <div class="dashgrid">
    <div class="card hero"><div class="kicker">● WORKSTATION READY / DEMO MODE</div><div class="brain-watermark" aria-label="Interactive illustrative 3D brain visualization" role="img">
      <div id="overviewBrainCanvas" aria-label="Rotating 3D brain illustration"></div>
      <div class="brain-hud hud-top"><span class="hud-live"></span> NEURAL VOLUME / 3D</div>
      <div class="brain-hud hud-bottom"><span>MODEL PREVIEW</span><b>INTERACTIVE</b></div>
      <div class="brain-callout"><i></i><span>REGION OVERLAY</span></div>
      <div class="brain-scanline"></div>
    </div><h2>Explore multimodal brain volumes</h2><p>Start with a sample case or select four MRI sequence files to explore the frontend workflow.</p><button class="btn primary" onclick="showPage('New Scan')">＋ Create scan</button> <button class="btn secondary" onclick="showPage('MRI Viewer')">◉ Open viewer</button></div>
    <div class="card"><h3>Quick actions</h3><button class="quick" onclick="showPage('New Scan')"><span>♧</span><span><b>Upload MRI sequences</b><small>T1, T1Gd, T2 and FLAIR</small></span>›</button><button class="quick" onclick="showPage('MRI Viewer')"><span>◎</span><span><b>Open 3D viewer</b><small>Illustrative regions and slices</small></span>›</button><button class="quick" onclick="showPage('Reports')"><span>▤</span><span><b>View reports</b><small>Browse demo reports</small></span>›</button></div>
  </div>
  <div class="card"><h3>Recent demo cases</h3><div class="table-scroll"><table><thead><tr><th>CASE ID</th><th>DATE</th><th>STATUS</th><th>REGIONS / METRICS</th><th></th></tr></thead><tbody><tr><td class="case">DEMO-024</td><td>16 Oct 2026</td><td><span class="pill">● Ready</span></td><td>3 regions / Not evaluated</td><td><button class="btn secondary" onclick="showPage('MRI Viewer')">Open</button></td></tr><tr><td class="case">DEMO-023</td><td>15 Oct 2026</td><td><span class="pill">● Ready</span></td><td>3 regions / Not evaluated</td><td><button class="btn secondary" onclick="showPage('MRI Viewer')">Open</button></td></tr><tr><td class="case">DEMO-022</td><td>14 Oct 2026</td><td><span class="pill">● Review</span></td><td>Illustrative</td><td><button class="btn secondary" onclick="showPage('MRI Viewer')">Open</button></td></tr></tbody></table></div></div>
</section>

<section class="page hidden" id="New Scan">
  <div class="heading"><div><div class="eyebrow">INPUT WORKSPACE</div><h1>New scan</h1><p>Select the four MRI sequences for a local frontend demonstration.</p></div></div>
  <div class="notice">DEMO MODE — Files are not uploaded to a server. This page does not parse MRI data or run an AI model.</div>
  <div class="card"><h3>MRI sequence files <span id="fileCount" style="color:var(--cyan);font-size:12px">0 / 4 selected</span></h3><p style="color:var(--muted);font-size:12px;margin-top:8px">Choose one .nii or .nii.gz file for each sequence.</p>
    <div class="upload-grid" id="uploadGrid"></div>
    <div class="mask-upload"><label for="maskFile">Optional: load an existing segmentation mask (.nii / .nii.gz)</label><p style="margin-top:6px">Use a mask generated by a compatible segmentation tool/model. This app does not generate a tumour mask by itself.</p><input id="maskFile" type="file" accept=".nii,.nii.gz" onchange="chooseMask(this)"><span id="maskStatus" style="display:block;margin-top:8px;color:var(--muted);font-size:11px">No segmentation mask loaded.</span></div>
    <div class="validation-list" id="validationList">
      <div class="validation-item"><span class="v-icon">○</span><span>Select all four sequences to run basic file checks.</span></div>
    </div>
    <div class="validation-summary" id="validationSummary">Basic browser-side checks only. NIfTI header, orientation, dimensions, and registration checks require a NIfTI parser/backend.</div>
    <div class="upload-actions"><button class="btn secondary" onclick="clearFiles()">Clear all</button><span id="uploadMessage" style="color:var(--muted);font-size:12px"></span><button class="btn primary" id="analyzeBtn" onclick="runDemo()" disabled>Start demo analysis</button></div>
  </div>
  <div class="warning">Research and education only. Do not use this frontend demo for clinical decisions.</div>
</section>

<section class="page hidden" id="MRI Viewer">
  <div class="heading"><div><div class="eyebrow">NEUROSCOPE 3D / VISUALISATION</div><h1>MRI Viewer</h1><p>Explore an illustrative 3D brain workspace and sample region overlays.</p></div></div>
  <div class="notice">DEMO MODE — Illustrative anatomy and overlays only. No real MRI segmentation is loaded.</div>
  <div class="viewer-grid">
    <div class="card"><h3>3D brain overview</h3><div class="brain-view" id="brainView3D">
      <div id="brain3dCanvas" aria-label="Interactive illustrative 3D brain model"></div><div class="orientation-cube" aria-label="Orientation reference">R / L<br>A / P<br>S / I</div>
      <div class="brain-hint">DRAG TO ROTATE · SCROLL TO ZOOM</div>
    </div>
    <div class="brain-controls">
      <button class="btn secondary" type="button" onclick="resetBrainView()">⟲ Reset view</button>
      <button class="btn secondary" type="button" id="rotateBrainBtn" onclick="toggleBrainRotation()">Ⅱ Pause rotation</button>
      <button class="btn secondary" type="button" onclick="toggleBrainTumour()">◉ Toggle overlays</button><button class="btn secondary" type="button" onclick="toggleCinematic()">⛶ Presentation mode</button>
    </div><p style="color:var(--muted);font-size:11px">Illustrative geometry · World coordinates unavailable</p></div>
    <div class="card"><h3>Region overlays</h3><div class="region"><label><span style="color:#22d3ee">● WT — Whole Tumour</span><input type="checkbox" checked onchange="toggleRegion('wt',this.checked)"></label><input type="range" min="0" max="100" value="70"></div><div class="region"><label><span style="color:#a78bfa">● TC — Tumour Core</span><input type="checkbox" checked onchange="toggleRegion('tc',this.checked)"></label><input type="range" min="0" max="100" value="75"></div><div class="region"><label><span style="color:#fb7185">● ET — Enhancing Tumour</span><input type="checkbox" checked onchange="toggleRegion('et',this.checked)"></label><input type="range" min="0" max="100" value="85"></div><p style="color:var(--muted);font-size:11px;margin-top:15px">Overlay controls demonstrate the future viewer interface.</p>
      <label class="uncertainty-toggle"><input type="checkbox" id="uncertaintyToggle" onchange="toggleUncertainty(this.checked)"> Show uncertainty heatmap</label>
      <div class="uncertainty-legend" id="uncertaintyLegend">Illustrative uncertainty overlay only. A real heatmap requires calibrated model probabilities or uncertainty estimates; this is not a measured confidence map.</div>
    </div>
  </div>
  <div class="slices"><div class="card"><b>AXIAL</b><div class="slice" id="axialSlice"><svg class="anatomy-placeholder" viewBox="0 0 360 190" aria-label="Illustrative axial brain MRI-style slice" role="img"><defs><radialGradient id="mriGray1" cx="44%" cy="36%" r="70%"><stop stop-color="#d8e0e9"/><stop offset=".48" stop-color="#8999ab"/><stop offset=".82" stop-color="#4a5a6d"/><stop offset="1" stop-color="#1b2939"/></radialGradient><radialGradient id="axCore"><stop stop-color="#aebdcd"/><stop offset="1" stop-color="#536477"/></radialGradient></defs><defs><radialGradient id="sliceNeonBrainFill" cx="45%" cy="32%" r="78%"><stop stop-color="#8cecff"/><stop offset=".28" stop-color="#367cff"/><stop offset=".62" stop-color="#153b9c"/><stop offset=".88" stop-color="#081b4c"/><stop offset="1" stop-color="#030a20"/></radialGradient></defs><path class="brain-outline" d="M180 20 C158 7 128 13 108 25 C80 39 63 61 61 87 C56 113 71 140 91 153 C109 169 135 173 157 166 C170 162 176 153 180 147 C185 155 194 163 208 167 C232 175 257 163 275 148 C296 130 305 105 298 80 C292 54 273 35 248 24 C225 12 199 11 180 20Z"/><path class="deep" d="M163 70 C151 61 139 66 137 78 C134 90 145 97 157 96 C166 95 171 86 169 79Z M197 70 C209 61 221 66 223 78 C226 90 215 97 203 96 C194 95 189 86 191 79Z"/><g class="sulci"><path d="M96 48 Q115 37 126 54 T148 59 Q160 52 153 39"/><path d="M76 76 Q95 62 107 76 T130 84 Q141 91 133 106"/><path d="M82 119 Q102 105 113 122 T139 136 Q150 145 143 157"/><path d="M121 31 Q133 44 126 58 T140 74"/><path d="M155 108 Q143 119 154 131 T164 151"/><path d="M264 47 Q245 36 234 53 T212 59 Q200 52 207 39"/><path d="M284 76 Q265 62 253 76 T230 84 Q219 91 227 106"/><path d="M278 119 Q258 105 247 122 T221 136 Q210 145 217 157"/><path d="M239 31 Q227 44 234 58 T220 74"/><path d="M205 108 Q217 119 206 131 T196 151"/><path d="M105 95 Q119 88 123 101 M250 96 Q236 88 232 101"/></g><g class="sulci-light"><path d="M88 57 Q105 47 114 60 T137 67 M88 132 Q109 119 125 140 M145 27 Q158 38 151 51 M272 57 Q255 47 246 60 T223 67 M272 132 Q251 119 235 140 M215 27 Q202 38 209 51"/></g><path class="midline" d="M180 29 Q174 54 180 70 Q185 87 180 105 Q176 126 180 147"/></svg><canvas class="real-slice-canvas" id="axialCanvas"></canvas><i class="crosshair-h"></i><i class="crosshair-v"></i><i class="uncertainty-blob"></i></div><small style="color:var(--muted)">Synthetic anatomy illustration · upload MRI for real slices</small></div><div class="card"><b>CORONAL</b><div class="slice coronal" id="coronalSlice"><svg class="anatomy-placeholder" viewBox="0 0 360 190" aria-label="Illustrative coronal brain MRI-style slice" role="img"><defs><radialGradient id="mriGray2" cx="46%" cy="28%" r="78%"><stop stop-color="#dce4ed"/><stop offset=".5" stop-color="#899aaf"/><stop offset=".86" stop-color="#4a5a6c"/><stop offset="1" stop-color="#172536"/></radialGradient></defs><defs><radialGradient id="sliceNeonBrainFill" cx="45%" cy="32%" r="78%"><stop stop-color="#8cecff"/><stop offset=".28" stop-color="#367cff"/><stop offset=".62" stop-color="#153b9c"/><stop offset=".88" stop-color="#081b4c"/><stop offset="1" stop-color="#030a20"/></radialGradient></defs><path class="brain-outline" d="M180 27 C151 20 121 27 97 42 C69 59 58 81 65 105 C72 129 96 147 122 154 C144 160 164 154 180 144 C196 154 216 160 238 154 C264 147 288 129 295 105 C302 81 291 59 263 42 C239 27 209 20 180 27Z"/><path class="deep" d="M157 67 C145 57 132 64 136 79 Q143 94 159 92 L174 86 L174 111 Q180 119 186 111 L186 86 L201 92 C217 94 224 79 224 79 C228 64 215 57 203 67 L180 83Z"/><g class="sulci"><path d="M91 57 Q112 48 123 65 T149 69 Q160 76 150 87"/><path d="M75 88 Q93 76 107 91 T132 105 Q143 113 130 127"/><path d="M108 137 Q126 121 143 137 M143 42 Q153 52 148 62"/><path d="M269 57 Q248 48 237 65 T211 69 Q200 76 210 87"/><path d="M285 88 Q267 76 253 91 T228 105 Q217 113 230 127"/><path d="M252 137 Q234 121 217 137 M217 42 Q207 52 212 62"/></g><g class="sulci-light"><path d="M94 67 Q113 57 132 77 M88 105 Q108 94 120 117 M126 144 Q145 139 157 149 M266 67 Q247 57 228 77 M272 105 Q252 94 240 117 M234 144 Q215 139 203 149"/></g><path class="midline" d="M180 31 Q174 54 180 76 Q185 101 180 143"/></svg><canvas class="real-slice-canvas" id="coronalCanvas"></canvas><i class="crosshair-h"></i><i class="crosshair-v"></i><i class="uncertainty-blob"></i></div><small style="color:var(--muted)">Synthetic anatomy illustration · upload MRI for real slices</small></div><div class="card"><b>SAGITTAL</b><div class="slice sagittal" id="sagittalSlice"><svg class="anatomy-placeholder" viewBox="0 0 360 190" aria-label="Illustrative sagittal brain MRI-style slice" role="img"><defs><radialGradient id="mriGray3" cx="42%" cy="35%" r="75%"><stop stop-color="#dce4ed"/><stop offset=".48" stop-color="#8d9daf"/><stop offset=".84" stop-color="#4b5b6d"/><stop offset="1" stop-color="#182637"/></radialGradient></defs><defs><radialGradient id="sliceNeonBrainFill" cx="45%" cy="32%" r="78%"><stop stop-color="#8cecff"/><stop offset=".28" stop-color="#367cff"/><stop offset=".62" stop-color="#153b9c"/><stop offset=".88" stop-color="#081b4c"/><stop offset="1" stop-color="#030a20"/></radialGradient></defs><path class="brain-outline" d="M155 20 C126 21 105 42 100 68 C92 95 104 120 120 137 C133 151 152 158 172 154 C193 151 213 138 225 119 C239 98 237 69 224 48 C209 24 182 15 155 20Z"/><path class="deep" d="M124 75 Q146 54 171 65 Q193 73 199 90 Q184 103 164 96 Q144 89 124 99Z"/><path class="deep" d="M172 116 Q194 105 207 120 Q211 135 193 143 Q176 143 169 131Z"/><g class="sulci"><path d="M123 47 Q144 37 157 52 T182 57 Q194 60 190 71"/><path d="M108 78 Q125 67 139 80 T159 84"/><path d="M111 107 Q128 93 143 109 T164 116"/><path d="M135 136 Q151 124 164 138"/><path d="M174 36 Q185 45 178 56 M208 59 Q194 49 187 65"/><path d="M214 91 Q202 80 195 96 M202 112 Q190 105 185 119"/></g><g class="sulci-light"><path d="M120 55 Q140 47 153 61 M108 88 Q127 78 143 93 M119 119 Q138 107 151 125 M145 145 Q159 135 169 146 M202 70 Q190 62 181 75"/></g><path class="midline" d="M135 68 Q158 58 181 72 Q196 82 186 94 Q168 105 147 91 Q133 84 135 68Z"/><path d="M205 122 Q220 126 220 139 Q214 150 199 148 Q190 145 193 137Z" fill="#91a2b6" stroke="#dce7f3" stroke-width="1"/></svg><canvas class="real-slice-canvas" id="sagittalCanvas"></canvas><i class="crosshair-h"></i><i class="crosshair-v"></i><i class="uncertainty-blob"></i></div><small style="color:var(--muted)">Synthetic anatomy illustration · upload MRI for real slices</small></div></div>
  <div class="slice-navigator">
    <div class="slice-nav-top"><strong>Linked slice navigator</strong><span id="slicePosition">Position: 50 / 100</span></div>
    <input id="sliceSlider" type="range" min="0" max="100" value="50" aria-label="Illustrative slice position" oninput="updateLinkedSlices(this.value)">
    <p>Move the slider to update the crosshairs in all three slice panels. The moving cyan beam is a decorative viewer effect and does not modify MRI pixels. This is a UI demonstration; true anatomical synchronization requires parsed MRI volumes and spatial transforms.</p>
  </div>
  <div class="feature-panel"><h3>Real MRI controls</h3><p id="niftiStatus">No NIfTI volume parsed yet. Select MRI sequences on the New Scan page, then load a volume into the viewer.</p>
    <div class="viewer-toolbar"><label style="font-size:11px;color:var(--muted)">Slice index <input id="realSliceSlider" type="range" min="0" max="100" value="50" oninput="setRealSlice(this.value)" style="vertical-align:middle;max-width:220px;accent-color:var(--cyan)"></label><button class="btn secondary" onclick="toggleMaskOverlay()">Toggle mask overlay</button><button class="btn secondary" onclick="fitRealSlices()">Fit slices</button><label style="font-size:11px;color:var(--muted)">Sequence <select id="viewerSequence" style="background:#0b121d;color:#dbeafe;border:1px solid var(--border);border-radius:8px;padding:8px"><option>T1Gd</option><option>T1</option><option>T2</option><option>FLAIR</option></select></label><button class="btn secondary" onclick="loadViewerVolume()">Load selected sequence</button><label style="font-size:11px;color:var(--muted)">Mask opacity <input id="maskOpacity" type="range" min="0" max="100" value="65" oninput="drawRealSlices()" style="vertical-align:middle;max-width:120px;accent-color:var(--cyan)"></label><button class="btn secondary" onclick="printResearchReport()">Export / Print PDF</button></div>
    <div class="feature-grid"><div class="feature-stat"><div class="label">VOLUME DIMENSIONS</div><div class="value" id="volumeDimensions">—</div><div class="sub">Voxel grid dimensions</div></div><div class="feature-stat"><div class="label">VOXEL SPACING</div><div class="value" id="voxelSpacing">—</div><div class="sub">From NIfTI header when available</div></div><div class="feature-stat"><div class="label">MASK VOXELS</div><div class="value" id="maskVoxelCount">—</div><div class="sub">Non-zero labels in loaded mask</div></div><div class="feature-stat"><div class="label">MASK VOLUME</div><div class="value" id="maskVolume">—</div><div class="sub">Calculated from mask voxels × voxel spacing</div></div></div>
    <div class="compare-row"><div class="compare-box"><h4>Scan comparison · Mask A</h4><p>Current segmentation mask.</p><span id="compareA">Not loaded</span></div><div class="compare-box"><h4>Scan comparison · Mask B</h4><p>Optional second scan mask for a basic measurement comparison.</p><input id="compareMaskFile" type="file" accept=".nii,.nii.gz" onchange="chooseComparisonMask(this)"><span id="compareB" style="display:block;margin-top:8px;color:var(--muted);font-size:11px">No comparison mask loaded.</span></div></div>
    <p id="comparisonResult" style="margin-top:12px">Comparison requires two compatible segmentation masks. This tool does not register scans; volume differences should not be interpreted as tumour progression without clinical review and validated registration.</p>
  </div>
  <div class="warning">This viewer can render locally parsed NIfTI slices and calculate volumes from an uploaded mask. It does not produce tumour segmentation; 3D brain anatomy remains an illustrative template and is not spatially aligned to the MRI.</div>
</section>

<section class="page hidden" id="Measurements">
  <div class="heading"><div><div class="eyebrow">QUANTITATIVE SUMMARY</div><h1>Measurements</h1><p>Review example region volumes and measurement units.</p></div></div>
  <div class="notice" id="measurementNotice">No segmentation mask loaded. The figures below are illustrative examples, not calculated results.</div>
  <div class="measurements"><div class="card"><div class="eyebrow">WT / WHOLE TUMOUR</div><div class="region-number" id="measureWT">18.4 mL*</div><p style="color:var(--muted);font-size:12px" id="measureWTSub">Illustrative sample</p></div><div class="card"><div class="eyebrow">TC / TUMOUR CORE</div><div class="region-number" id="measureTC">7.2 mL*</div><p style="color:var(--muted);font-size:12px" id="measureTCSub">Illustrative sample</p></div><div class="card"><div class="eyebrow">ET / ENHANCING TUMOUR</div><div class="region-number" id="measureET">2.8 mL*</div><p style="color:var(--muted);font-size:12px" id="measureETSub">Illustrative sample</p></div></div>
  <div class="card" style="margin-top:20px"><h3>Volume calculation</h3><p style="color:var(--cyan);font-family:monospace;margin:14px 0">Volume (mL) = voxel count × voxel spacing (mm³) ÷ 1000</p><p style="color:var(--muted);font-size:12px">Real volume requires a valid segmentation mask and voxel spacing from the MRI header.</p></div>
</section>

<section class="page hidden" id="Reports">
  <div class="heading"><div><div class="eyebrow">REPORT LIBRARY</div><h1>Reports</h1><p>Export a clearly labelled demonstration report.</p></div><button class="btn primary" onclick="downloadReport()">↓ Download report</button></div>
  <div class="notice">DEMO REPORTS — The sample volumes are fictional. Real AI metrics are unavailable.</div>
  <div class="card"><h3>Available demo reports</h3><div class="table-scroll"><table><thead><tr><th>CASE</th><th>TYPE</th><th>STATUS</th><th>ACTION</th></tr></thead><tbody><tr><td class="case">DEMO-024</td><td>Summary report</td><td><span class="pill">Available</span></td><td><button class="btn secondary" onclick="downloadReport()">Download</button></td></tr><tr><td class="case">DEMO-023</td><td>Summary report</td><td><span class="pill">Available</span></td><td><button class="btn secondary" onclick="downloadReport()">Download</button></td></tr><tr><td class="case">DEMO-022</td><td>Summary report</td><td><span class="pill">Available</span></td><td><button class="btn secondary" onclick="downloadReport()">Download</button></td></tr></tbody></table></div></div>
  <div class="warning">Dice, sensitivity, and other evaluation metrics are not available because no real model evaluation has been connected.</div>
</section>

<section class="page hidden" id="Settings">
  <div class="heading"><div><div class="eyebrow">WORKSPACE PREFERENCES</div><h1>Settings</h1><p>Manage local demo preferences.</p></div></div>
  <div class="card"><h3>System configuration</h3><div class="region"><b>Theme</b><p style="color:var(--muted);margin-top:7px">Dark clinical workstation</p></div><div class="region"><b>Backend connection</b><p style="color:var(--muted);margin-top:7px">Not connected — frontend only</p></div><div class="region"><b>AI model</b><p style="color:var(--muted);margin-top:7px">Not connected</p></div><button class="btn secondary" onclick="clearFiles();showPage('Dashboard')">Reset demo state</button></div>
</section>

<section class="page hidden" id="About">
  <div class="heading"><div><div class="eyebrow">RESEARCH PROTOTYPE</div><h1>About NeuroScope 3D</h1><p>A frontend demonstration for a future multimodal brain MRI segmentation and visualisation workflow.</p></div></div>
  <div class="dashgrid"><div class="card"><h3>Project workflow</h3><p style="color:var(--muted);line-height:2">01 — Select T1, T1Gd, T2 and FLAIR MRI sequences.<br>02 — Validate and process volumes in a future backend.<br>03 — Visualise tumour regions in 3D and linked slices.<br>04 — Calculate volumes and create a report.</p></div><div class="card"><h3>Technology</h3><p style="color:var(--muted);line-height:2">HTML · CSS · JavaScript<br>Future integration: Python, FastAPI, PyTorch, MONAI and NIfTI tools.</p></div></div>
  <div class="warning">Research and educational prototype only. Not a medical device. Not for diagnosis or treatment decisions.</div>
<div class="feature-panel"><h3>Model & provenance panel</h3><p>Model status: <strong style="color:var(--cyan)">Not connected in this frontend</strong></p><p>Input sequences expected: T1, T1Gd, T2, FLAIR. Example model family for future integration: MONAI SegResNet / BraTS-style multi-modal segmentation. Before presenting results, record the exact model checkpoint, version, licence, preprocessing, validation cohort, Dice scores, sensitivity, and known limitations.</p><p>Privacy: NIfTI parsing in this page runs in your browser. No files are intentionally uploaded to a third-party service by this HTML. External libraries load from a CDN; use local copies for an offline deployment.</p></div></section>
<footer><span>NEUROSCOPE 3D · FRONTEND WORKSTATION</span><span>● Local demo · Not for clinical use</span></footer>
</div>
</main>
</div>


<div class="analysis-overlay" id="analysisOverlay" role="dialog" aria-modal="true" aria-labelledby="analysisTitle">
  <div class="analysis-modal">
    <div class="analysis-orb">✳</div>
    <h2 id="analysisTitle">Preparing analysis</h2>
    <p id="analysisDescription">Running the illustrative workflow sequence.</p>
    <div class="analysis-steps" id="analysisSteps">
      <div class="analysis-step" data-step="0"><span class="step-dot">1</span>Validate selected files</div>
      <div class="analysis-step" data-step="1"><span class="step-dot">2</span>Preprocessing (simulated)</div>
      <div class="analysis-step" data-step="2"><span class="step-dot">3</span>AI segmentation (not connected)</div>
      <div class="analysis-step" data-step="3"><span class="step-dot">4</span>Prepare viewer workspace</div>
    </div>
    <div class="progress-track"><div class="progress-fill" id="analysisProgress"></div></div>
    <div class="analysis-meta"><span id="analysisStage">DEMO WORKFLOW</span><span id="analysisPercent">0%</span></div>
    <div class="analysis-disclaimer">Demo animation only: no AI model is executed and no tumour prediction is produced by this frontend.</div>
    <button class="btn secondary" id="analysisClose" style="width:100%;margin-top:18px;display:none" onclick="closeAnalysis()">Close and view demo</button>
  </div>
</div>

<script src="https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/nifti-reader-js@0.6.8/dist/nifti-reader.js"></script>

<script>

// ===== Premium interactive 3D brain on Overview =====
let overviewRenderer=null, overviewScene=null, overviewCamera=null, overviewBrain=null, overviewAnimationId=null;
let overviewRotation={x:0.04,y:0.45}, overviewTarget={x:0.04,y:0.45}, overviewDrag=false, overviewPointer={x:0,y:0};
function initOverviewBrain(){
  const host=document.getElementById('overviewBrainCanvas');
  if(!host||!window.THREE||host.dataset.ready==='1'||!brainGroup)return;
  host.dataset.ready='1';
  overviewScene=new THREE.Scene();
  overviewCamera=new THREE.PerspectiveCamera(35,1,0.1,100);
  overviewCamera.position.set(0,0.03,5.45);
  overviewRenderer=new THREE.WebGLRenderer({antialias:true,alpha:true,powerPreference:'low-power'});
  overviewRenderer.setPixelRatio(Math.min(window.devicePixelRatio||1,1.75));
  overviewRenderer.outputColorSpace=THREE.SRGBColorSpace;
  host.appendChild(overviewRenderer.domElement);
  overviewScene.add(new THREE.AmbientLight(0xb9e8ff,1.45));
  const key=new THREE.DirectionalLight(0xe9faff,2.35);key.position.set(3,4,5);overviewScene.add(key);
  const cyan=new THREE.PointLight(0x22d3ee,15,13);cyan.position.set(-3,1,2);overviewScene.add(cyan);
  const violet=new THREE.PointLight(0x8b5cf6,10,12);violet.position.set(2,-2,-3);overviewScene.add(violet);
  overviewBrain=brainGroup.clone(true);overviewBrain.scale.setScalar(0.88);overviewBrain.rotation.set(0.04,0.45,0);overviewScene.add(overviewBrain);
  // Fine orbital rings frame the brain like a scientific visualization, not a toy icon.
  const ringMat=new THREE.MeshBasicMaterial({color:0x3ccfe6,transparent:true,opacity:0.2});
  const ring1=new THREE.Mesh(new THREE.TorusGeometry(1.72,0.006,5,144),ringMat);ring1.rotation.set(1.14,0.15,0.2);overviewScene.add(ring1);
  const ring2=new THREE.Mesh(new THREE.TorusGeometry(1.92,0.004,5,144),new THREE.MeshBasicMaterial({color:0x8b7bfa,transparent:true,opacity:0.13}));ring2.rotation.set(0.32,1.0,0.35);overviewScene.add(ring2);
  const dotsGeo=new THREE.BufferGeometry(), dots=[];
  for(let i=0;i<125;i++){
    const a=i*2.399963, r=1.7+(i%17)/17*1.05;
    dots.push(Math.cos(a)*r,Math.sin(a*0.73)*1.2,Math.sin(a)*r*0.43);
  }
  dotsGeo.setAttribute('position',new THREE.Float32BufferAttribute(dots,3));
  overviewScene.add(new THREE.Points(dotsGeo,new THREE.PointsMaterial({color:0x62dff2,size:0.018,transparent:true,opacity:0.62,sizeAttenuation:true})));
  const resize=()=>{if(!overviewRenderer)return;const w=Math.max(host.clientWidth,1),h=Math.max(host.clientHeight,1);overviewRenderer.setSize(w,h,false);overviewCamera.aspect=w/h;overviewCamera.updateProjectionMatrix();};
  if(window.ResizeObserver)new ResizeObserver(resize).observe(host);else window.addEventListener('resize',resize);
  resize();
  const canvas=overviewRenderer.domElement;
  canvas.addEventListener('pointerdown',e=>{overviewDrag=true;overviewPointer={x:e.clientX,y:e.clientY};canvas.setPointerCapture(e.pointerId)});
  canvas.addEventListener('pointermove',e=>{if(!overviewDrag)return;overviewTarget.y+=(e.clientX-overviewPointer.x)*0.008;overviewTarget.x=Math.max(-0.65,Math.min(0.8,overviewTarget.x+(e.clientY-overviewPointer.y)*0.006));overviewPointer={x:e.clientX,y:e.clientY}});
  const stop=()=>overviewDrag=false;canvas.addEventListener('pointerup',stop);canvas.addEventListener('pointercancel',stop);
  canvas.addEventListener('wheel',e=>{e.preventDefault();overviewCamera.position.z=Math.max(4.6,Math.min(6.6,overviewCamera.position.z+e.deltaY*0.002))},{passive:false});
  const tick=()=>{overviewAnimationId=requestAnimationFrame(tick);if(!overviewDrag)overviewTarget.y+=0.0011;overviewRotation.x+=(overviewTarget.x-overviewRotation.x)*0.055;overviewRotation.y+=(overviewTarget.y-overviewRotation.y)*0.055;if(overviewBrain){overviewBrain.rotation.x=overviewRotation.x;overviewBrain.rotation.y=overviewRotation.y;overviewBrain.position.y=Math.sin(performance.now()*0.0006)*0.035;}ring1.rotation.z+=0.0007;ring2.rotation.y-=0.00045;overviewRenderer.render(overviewScene,overviewCamera)};
  tick();
}

// ===== Interactive illustrative 3D brain (Three.js) =====
// Stylised visual demo only; not anatomical reconstruction or an AI prediction.
let brainScene, brainCamera, brainRenderer, brainGroup, tumourGroup, brainAnimationId;
let brainAutoRotate = true, brainOverlaysVisible = true, brainDragging = false;
let brainPointer = {x:0,y:0}, brainTargetRotation = {x:0.08,y:0.35};
let brainCurrentRotation = {x:0.08,y:0.35};
let brainZoom = 7.8;

function initBrain3D(){
  const host=document.getElementById('brain3dCanvas');
  if(!host || !window.THREE || host.dataset.ready==='1') return;
  host.dataset.ready='1';
  brainScene=new THREE.Scene();
  brainCamera=new THREE.PerspectiveCamera(36,1,0.1,100);
  brainCamera.position.set(0,-0.03,brainZoom);
  brainRenderer=new THREE.WebGLRenderer({antialias:true,alpha:true});
  brainRenderer.setPixelRatio(Math.min(window.devicePixelRatio||1,2));
  brainRenderer.outputColorSpace=THREE.SRGBColorSpace;
  host.appendChild(brainRenderer.domElement);

  brainScene.add(new THREE.AmbientLight(0x8bbcff,1.7));
  const keyLight=new THREE.DirectionalLight(0x70baff,3.3);
  keyLight.position.set(4,5,7);brainScene.add(keyLight);
  const rimLight=new THREE.PointLight(0x147bff,24,18);
  rimLight.position.set(-4,1,-3);brainScene.add(rimLight);
  const purpleLight=new THREE.PointLight(0x276bff,13,12);
  purpleLight.position.set(3,-2,3);brainScene.add(purpleLight);

  brainGroup=new THREE.Group();brainScene.add(brainGroup);

  // Organic hemispheres: gently deform a dense surface and add irregular sulci/gyri.
  const brainMaterial = new THREE.MeshStandardMaterial({
    color:0x174dca, emissive:0x073cff, emissiveIntensity:0.42, roughness:0.48, metalness:0.08,
    transparent:true, opacity:0.99
  });
  function surfacePoint(side, u, v, extra=0){
    // u = longitude, v = latitude; deterministic irregular folds avoid a plastic sphere look.
    const lat=v, lon=u;
    const fold =
      0.048*Math.sin(7.0*lon+2.4*Math.sin(3.0*lat)+side)*Math.cos(8.5*lat) +
      0.032*Math.sin(12.0*lat+2.1*Math.cos(4.0*lon+side))*Math.sin(5.0*lon) +
      0.019*Math.cos(17.0*lon-5.0*lat)*Math.sin(11.0*lat);
    const radius=1+fold+extra;
    const x=side*0.47 + 0.91*radius*Math.cos(lat)*Math.sin(lon);
    const y=0.04 + 1.12*radius*Math.sin(lat);
    const z=0.82*radius*Math.cos(lat)*Math.cos(lon);
    return new THREE.Vector3(x,y,z);
  }
  [-1,1].forEach(side=>{
    const geo=new THREE.SphereGeometry(1,112,84);
    const pos=geo.attributes.position;
    for(let i=0;i<pos.count;i++){
      const x=pos.getX(i),y=pos.getY(i),z=pos.getZ(i);
      const lon=Math.atan2(x,z), lat=Math.asin(Math.max(-1,Math.min(1,y)));
      const fold =
        0.048*Math.sin(7.0*lon+2.4*Math.sin(3.0*lat)+side)*Math.cos(8.5*lat) +
        0.032*Math.sin(12.0*lat+2.1*Math.cos(4.0*lon+side))*Math.sin(5.0*lon) +
        0.019*Math.cos(17.0*lon-5.0*lat)*Math.sin(11.0*lat);
      const r=1+fold;
      pos.setXYZ(i,x*r*0.91,y*r*1.12,z*r*0.82);
    }
    geo.computeVertexNormals();
    const hemi=new THREE.Mesh(geo,brainMaterial.clone());
    hemi.material.color.set(side<0?0x1d55dc:0x103cae);
    hemi.material.emissive.set(side<0?0x075bff:0x062dca);
    hemi.material.emissiveIntensity=0.55;
    hemi.position.set(side*0.47,0.04,0);
    brainGroup.add(hemi);

    // Fine, branching-looking curved grooves distributed over the hemisphere.
    for(let i=0;i<30;i++){
      const lat=-1.02+(i/29)*2.04;
      const phase=i*2.399+side*0.6;
      const points=[];
      for(let j=0;j<=70;j++){
        const t=-1.42+(j/70)*2.84;
        const curveLat=lat+0.075*Math.sin(t*3.1+phase)+0.028*Math.sin(t*8.0+phase*0.7);
        const lon=t+0.055*Math.sin(curveLat*5+phase);
        points.push(surfacePoint(side,lon,curveLat,0.012));
      }
      const grooveCurve=new THREE.CatmullRomCurve3(points);
      const groove=new THREE.Mesh(
        new THREE.TubeGeometry(grooveCurve,80, i%4===0?0.012:0.007,5,false),
        new THREE.MeshStandardMaterial({
          color:i%4===0?0x031a61:0x0b2c86, emissive:i%4===0?0x147bff:0x075cff, emissiveIntensity:i%4===0?0.48:0.24,
          roughness:0.72,transparent:true,opacity:i%4===0?0.82:0.65
        })
      );
      brainGroup.add(groove);
    }
    // Short secondary folds create a less uniform, more cortical silhouette.
    for(let i=0;i<22;i++){
      const lat=-0.88+((i*7)%21)/20*1.76;
      const lon=-1.15+((i*11)%23)/22*2.3;
      const points=[];
      for(let j=0;j<=24;j++){
        const t=j/24;
        const u=lon+(t-.5)*0.42+0.035*Math.sin(t*9+i);
        const v=lat+0.11*Math.sin(t*Math.PI)+0.025*Math.cos(t*12+i);
        points.push(surfacePoint(side,u,v,0.016));
      }
      const c=new THREE.CatmullRomCurve3(points);
      brainGroup.add(new THREE.Mesh(new THREE.TubeGeometry(c,28,0.006,4,false),
        new THREE.MeshStandardMaterial({color:0x8bdfff,emissive:0x177bff,emissiveIntensity:0.72,roughness:0.55,transparent:true,opacity:0.88})));
    }
  });

  // Cerebellum and brainstem provide a more recognizable overall silhouette.
  const cerebellum=new THREE.Group();
  const cerebMat=new THREE.MeshStandardMaterial({color:0x123b96,emissive:0x073bda,emissiveIntensity:0.38,roughness:0.7,metalness:0.02});
  for(let i=0;i<7;i++){
    const lobe=new THREE.Mesh(new THREE.SphereGeometry(0.24,32,24),cerebMat.clone());
    const angle=(i/7)*Math.PI*2;
    lobe.scale.set(1.18,0.72,0.72);
    lobe.position.set(0.22*Math.cos(angle),-0.73+0.10*Math.sin(angle*2),-0.52+0.10*Math.sin(angle));
    cerebellum.add(lobe);
  }
  for(let i=0;i<9;i++){
    const pts=[];
    for(let j=0;j<=28;j++){
      const t=j/28;
      pts.push(new THREE.Vector3(-0.42+t*0.84,-0.69+0.11*Math.sin(t*7+i*0.25),-0.61-0.035*Math.cos(t*8+i)));
    }
    const c=new THREE.CatmullRomCurve3(pts);
    cerebellum.add(new THREE.Mesh(new THREE.TubeGeometry(c,30,0.008,4,false),
      new THREE.MeshStandardMaterial({color:0x6acfff,emissive:0x0b73ff,emissiveIntensity:0.48,transparent:true,opacity:0.72})));
  }
  brainGroup.add(cerebellum);
  const stem=new THREE.Mesh(new THREE.CapsuleGeometry(0.19,0.68,8,24),
    new THREE.MeshStandardMaterial({color:0x1647b0,emissive:0x0b42d6,emissiveIntensity:0.38,roughness:0.66}));
  stem.position.set(0,-0.88,-0.12);stem.rotation.x=-0.22;brainGroup.add(stem);

  const fissure=new THREE.Mesh(new THREE.TorusGeometry(0.86,0.012,6,80,Math.PI*1.05),
    new THREE.MeshBasicMaterial({color:0x091421,transparent:true,opacity:0.8}));
  fissure.rotation.x=Math.PI/2;fissure.position.y=0.04;brainGroup.add(fissure);

  tumourGroup=new THREE.Group();
  [
    {r:0.48,color:0x22d3ee,opacity:0.35,pos:[0.72,0.18,0.61]},
    {r:0.34,color:0xa78bfa,opacity:0.57,pos:[0.78,0.18,0.65]},
    {r:0.21,color:0xfb7185,opacity:0.82,pos:[0.82,0.20,0.69]}
  ].forEach(spec=>{
    const mesh=new THREE.Mesh(new THREE.SphereGeometry(spec.r,40,32),
      new THREE.MeshStandardMaterial({color:spec.color,emissive:spec.color,emissiveIntensity:0.24,
        transparent:true,opacity:spec.opacity,roughness:0.28,metalness:0.08,depthWrite:false}));
    mesh.position.set(...spec.pos);tumourGroup.add(mesh);
    const outline=new THREE.Mesh(new THREE.SphereGeometry(spec.r*1.025,32,24),
      new THREE.MeshBasicMaterial({color:spec.color,wireframe:true,transparent:true,opacity:0.45}));
    outline.position.copy(mesh.position);tumourGroup.add(outline);
  });
  brainGroup.add(tumourGroup);
  const ring=new THREE.Mesh(new THREE.TorusGeometry(1.78,0.006,6,120),
    new THREE.MeshBasicMaterial({color:0x28718b,transparent:true,opacity:0.38}));
  ring.rotation.x=1.05;ring.rotation.y=0.22;brainGroup.add(ring);

  const resize=()=>{
    const w=Math.max(host.clientWidth,1),h=Math.max(host.clientHeight,1);
    brainRenderer.setSize(w,h,false);brainCamera.aspect=w/h;brainCamera.updateProjectionMatrix();
  };
  if(window.ResizeObserver)new ResizeObserver(resize).observe(host);
  else window.addEventListener('resize',resize);
  resize();

  const canvas=brainRenderer.domElement;
  canvas.addEventListener('pointerdown',e=>{
    brainDragging=true;brainPointer.x=e.clientX;brainPointer.y=e.clientY;canvas.setPointerCapture(e.pointerId);
  });
  canvas.addEventListener('pointermove',e=>{
    if(!brainDragging)return;
    brainTargetRotation.y+=(e.clientX-brainPointer.x)*0.008;
    brainTargetRotation.x+=(e.clientY-brainPointer.y)*0.006;
    brainTargetRotation.x=Math.max(-1.1,Math.min(1.1,brainTargetRotation.x));
    brainPointer.x=e.clientX;brainPointer.y=e.clientY;
  });
  const stopDrag=()=>{brainDragging=false};
  canvas.addEventListener('pointerup',stopDrag);canvas.addEventListener('pointercancel',stopDrag);
  canvas.addEventListener('wheel',e=>{
    e.preventDefault();brainZoom=Math.max(4.5,Math.min(11,brainZoom+e.deltaY*0.006));
  },{passive:false});

  const animate=()=>{
    brainAnimationId=requestAnimationFrame(animate);
    if(brainAutoRotate&&!brainDragging)brainTargetRotation.y+=0.0018;
    brainCurrentRotation.x+=(brainTargetRotation.x-brainCurrentRotation.x)*0.08;
    brainCurrentRotation.y+=(brainTargetRotation.y-brainCurrentRotation.y)*0.08;
    brainGroup.rotation.x=brainCurrentRotation.x;brainGroup.rotation.y=brainCurrentRotation.y;
    brainCamera.position.z+=(brainZoom-brainCamera.position.z)*0.12;
    // Decorative pulse belongs to the sample illustration only; uploaded mask pixels are not animated.
    if(tumourGroup){const pulse=1+0.035*Math.sin(performance.now()*0.0024);tumourGroup.scale.setScalar(pulse);tumourGroup.children.forEach((part,i)=>{if(part.material){part.material.opacity=(i%2===0?([0.35,0.57,0.82][Math.floor(i/2)]||0.5):0.45)*(0.92+0.08*Math.sin(performance.now()*0.0024));}})}
    brainRenderer.render(brainScene,brainCamera);
  };
  animate();
}
function resetBrainView(){brainTargetRotation={x:0.02,y:0.35};brainZoom=7.8}
function toggleBrainRotation(){
  brainAutoRotate=!brainAutoRotate;
  const btn=document.getElementById('rotateBrainBtn');
  if(btn)btn.textContent=brainAutoRotate?'Ⅱ Pause rotation':'▶ Resume rotation';
}
function toggleBrainTumour(){brainOverlaysVisible=!brainOverlaysVisible;if(tumourGroup)tumourGroup.visible=brainOverlaysVisible}


// ===== Local NIfTI parsing and mask measurements =====
let parsedVolumes={};
let currentVolume=null;
let currentMask=null;
let compareMaskData=null;
let maskOverlayEnabled=true;
let currentSliceIndex=0;
function readNiftiFile(file){
  return new Promise((resolve,reject)=>{
    if(!window.nifti){reject(new Error('NIfTI reader library did not load. Check internet access or use a local copy of nifti-reader-js.'));return;}
    const reader=new FileReader();
    reader.onerror=()=>reject(new Error('Could not read the selected file.'));
    reader.onload=()=>{
      try{
        let buf=reader.result;
        if(nifti.isCompressed(buf))buf=nifti.decompress(buf);
        if(!nifti.isNIFTI(buf))throw new Error('This file does not contain a valid NIfTI-1/2 header.');
        const header=nifti.readHeader(buf);
        const image=nifti.readImage(header,buf);
        const data=nifti.Utils.convertToTypedArray(header,image);
        const dims=[Number(header.dims[1]),Number(header.dims[2]),Number(header.dims[3])];
        if(dims.some(n=>!Number.isFinite(n)||n<1)||dims.reduce((a,b)=>a*b,1)>250000000)throw new Error('Unsupported or excessively large volume dimensions.');
        const spacing=[Number(header.pixDims[1])||1,Number(header.pixDims[2])||1,Number(header.pixDims[3])||1];
        resolve({name:file.name,header,data,dims,spacing,datatype:header.datatypeCode,bytes:file.size});
      }catch(e){reject(e)}
    };
    reader.readAsArrayBuffer(file);
  });
}
function chooseMask(input){
  const file=input.files&&input.files[0];if(!file)return;
  const status=document.getElementById('maskStatus');status.textContent='Reading mask locally…';
  readNiftiFile(file).then(v=>{
    currentMask=v;renderMaskStats(v);drawRealSlices();
    status.textContent='Loaded and parsed locally: '+v.name+' · '+v.dims.join(' × ');
    document.getElementById('compareA').textContent=v.name+' · '+v.dims.join('×');
    document.getElementById('niftiStatus').textContent='Segmentation mask parsed locally. MRI sequence rendering is available when a sequence volume is loaded.';
    updateMeasurements(v);updateComparison();
  }).catch(e=>{currentMask=null;status.textContent='Mask error: '+e.message;});
}
function loadSequenceVolume(key){
  const f=selected[key];if(!f)return Promise.reject(new Error('Select '+key+' first on the New Scan page.'));
  return readNiftiFile(f).then(v=>{currentVolume=v;parsedVolumes[key]=v;currentSliceIndex=Math.floor(v.dims[2]/2);const sl=document.getElementById('realSliceSlider');sl.max=Math.max(v.dims[0],v.dims[1],v.dims[2])-1;sl.value=currentSliceIndex;document.getElementById('volumeDimensions').textContent=v.dims.join(' × ');document.getElementById('voxelSpacing').textContent=v.spacing.map(x=>x.toFixed(2)).join(' / ')+' mm';document.getElementById('niftiStatus').textContent='Displaying '+key+' sequence locally: '+v.name+'. No data was uploaded.';drawRealSlices();return v;});
}
function drawRealSlices(){
  if(!currentVolume)return;
  const v=currentVolume,mask=currentMask;
  const validMask=mask&&mask.dims.every((n,i)=>n===v.dims[i])&&mask.spacing.every((n,i)=>Math.abs(n-v.spacing[i])<0.02);
  const maxIndex=Math.max(v.dims[0],v.dims[1],v.dims[2])-1;
  const slider=document.getElementById('realSliceSlider');if(slider){slider.max=maxIndex;currentSliceIndex=Math.max(0,Math.min(maxIndex,Number(slider.value)||currentSliceIndex));}
  const [nx,ny,nz]=v.dims;const data=v.data;
  // Robust display window estimated from sampled voxels, without modifying the source volume.
  let lo=Infinity,hi=-Infinity;const stride=Math.max(1,Math.floor(data.length/80000));
  for(let i=0;i<data.length;i+=stride){const x=Number(data[i]);if(Number.isFinite(x)){lo=Math.min(lo,x);hi=Math.max(hi,x)}}
  if(!Number.isFinite(lo)||!Number.isFinite(hi)||hi<=lo){lo=0;hi=1}
  function draw(canvasId,orientation){
    const canvas=document.getElementById(canvasId);if(!canvas)return;
    const [w,h]=orientation==='axial'?[nx,ny]:orientation==='coronal'?[nx,nz]:[ny,nz];
    canvas.width=w;canvas.height=h;const ctx=canvas.getContext('2d');const img=ctx.createImageData(w,h);
    for(let y=0;y<h;y++)for(let x=0;x<w;x++){
      let ix,iy,iz;
      if(orientation==='axial'){ix=x;iy=ny-1-y;iz=Math.min(nz-1,Math.floor((currentSliceIndex/Math.max(1,maxIndex))*(nz-1)));}
      else if(orientation==='coronal'){ix=x;iy=Math.min(ny-1,Math.floor((currentSliceIndex/Math.max(1,maxIndex))*(ny-1)));iz=nz-1-y;}
      else{ix=Math.min(nx-1,Math.floor((currentSliceIndex/Math.max(1,maxIndex))*(nx-1)));iy=x;iz=nz-1-y;}
      const idx=ix+nx*(iy+ny*iz),val=Number(data[idx]);const gray=Math.max(0,Math.min(255,Math.round((val-lo)/(hi-lo)*255)));const p=(x+y*w)*4;
      img.data[p]=gray;img.data[p+1]=gray;img.data[p+2]=gray;img.data[p+3]=255;
      if(maskOverlayEnabled&&validMask){const lab=Number(mask.data[idx]);if(lab>0){let c;if(lab===4)c=[251,113,133];else if(lab===1)c=[34,211,238];else if(lab===2)c=[167,139,250];else c=[250,204,21];const alpha=(Number(document.getElementById('maskOpacity')?.value??65)/100);img.data[p]=Math.round(img.data[p]*(1-alpha)+c[0]*alpha);img.data[p+1]=Math.round(img.data[p+1]*(1-alpha)+c[1]*alpha);img.data[p+2]=Math.round(img.data[p+2]*(1-alpha)+c[2]*alpha);}}
    }
    ctx.putImageData(img,0,0);
    const parent=canvas.closest('.slice');if(parent)parent.classList.add('has-real-data');
  }
  draw('axialCanvas','axial');draw('coronalCanvas','coronal');draw('sagittalCanvas','sagittal');
  document.getElementById('slicePosition').textContent='Slice index: '+currentSliceIndex+' / '+maxIndex;
  if(mask&&!validMask)document.getElementById('niftiStatus').textContent='MRI volume parsed. Mask dimensions/spacing do not match this sequence; overlay disabled to avoid misleading alignment.';
}
function loadViewerVolume(){const key=(document.getElementById('viewerSequence')||{}).value||'T1Gd';loadSequenceVolume(key).catch(e=>{document.getElementById('niftiStatus').textContent='Could not load '+key+': '+e.message;});}
function setRealSlice(v){currentSliceIndex=Number(v);drawRealSlices();}
function fitRealSlices(){if(currentVolume){currentSliceIndex=Math.floor(Math.max(...currentVolume.dims)/2);document.getElementById('realSliceSlider').value=currentSliceIndex;drawRealSlices();}}
function toggleMaskOverlay(){maskOverlayEnabled=!maskOverlayEnabled;drawRealSlices();}
function renderMaskStats(v){
  let wt=0,tc=0,et=0;
  for(let i=0;i<v.data.length;i++){const lab=Number(v.data[i]);if(lab>0)wt++;if(lab===1||lab===4)tc++;if(lab===4)et++;}
  // BraTS label convention: 1=necrotic/non-enhancing core, 2=edema, 4=enhancing tumour.
  // Whole tumour is labels 1,2,4; tumour core is 1,4; enhancing tumour is 4.
  wt=0;tc=0;et=0;
  for(let i=0;i<v.data.length;i++){const lab=Number(v.data[i]);if([1,2,4].includes(lab))wt++;if([1,4].includes(lab))tc++;if(lab===4)et++;}
  const voxelMl=v.spacing.reduce((a,b)=>a*b,1)/1000;
  const vals={wt:wt*voxelMl,tc:tc*voxelMl,et:et*voxelMl,voxels:wt,spacing:v.spacing,dims:v.dims};
  v.regionStats=vals;
  document.getElementById('maskVoxelCount').textContent=wt.toLocaleString();
  document.getElementById('maskVolume').textContent=vals.wt.toFixed(3)+' mL';
  updateMeasurements(v);
}
function updateMeasurements(v){
  const stats=v&&v.regionStats;if(!stats)return;
  document.getElementById('measurementNotice').textContent='Measurements calculated from the loaded segmentation mask using BraTS label convention (WT=1/2/4, TC=1/4, ET=4). Verify the mask label convention before relying on these figures.';
  [['WT',stats.wt],['TC',stats.tc],['ET',stats.et]].forEach(([k,n])=>{document.getElementById('measure'+k).textContent=n.toFixed(3)+' mL';document.getElementById('measure'+k+'Sub').textContent='Calculated from uploaded mask';});
}
function chooseComparisonMask(input){const f=input.files&&input.files[0];if(!f)return;document.getElementById('compareB').textContent='Reading locally…';readNiftiFile(f).then(v=>{compareMaskData=v;document.getElementById('compareB').textContent=v.name+' · '+v.dims.join('×');updateComparison();}).catch(e=>{compareMaskData=null;document.getElementById('compareB').textContent='Error: '+e.message;});}
function updateComparison(){const out=document.getElementById('comparisonResult');if(!out)return;if(!currentMask||!compareMaskData){out.textContent='Comparison requires two segmentation masks.';return;}const a=currentMask,b=compareMaskData;const compatible=a.dims.every((n,i)=>n===b.dims[i])&&a.spacing.every((n,i)=>Math.abs(n-b.spacing[i])<0.02);if(!compatible){out.textContent='Cannot compare: dimensions or voxel spacing differ. Register and harmonize scans before comparison.';return;}const av=a.regionStats?a.regionStats.wt:0;let count=0;for(let i=0;i<b.data.length;i++)if([1,2,4].includes(Number(b.data[i])))count++;const bv=count*b.spacing.reduce((x,y)=>x*y,1)/1000;const diff=bv-av;out.textContent='Mask A WT volume: '+av.toFixed(3)+' mL · Mask B WT volume: '+bv.toFixed(3)+' mL · Difference: '+(diff>=0?'+':'')+diff.toFixed(3)+' mL. Same dimensions/spacing does not prove anatomical registration; this is a raw volume comparison only.';}
function toggleCinematic(){document.body.classList.toggle('cinematic-mode');setTimeout(()=>{if(overviewRenderer&&document.getElementById('overviewBrainCanvas')){const h=document.getElementById('overviewBrainCanvas');overviewRenderer.setSize(Math.max(h.clientWidth,1),Math.max(h.clientHeight,1),false)}if(brainRenderer&&document.getElementById('brain3dCanvas')){const h=document.getElementById('brain3dCanvas');brainRenderer.setSize(Math.max(h.clientWidth,1),Math.max(h.clientHeight,1),false);brainCamera.aspect=Math.max(h.clientWidth,1)/Math.max(h.clientHeight,1);brainCamera.updateProjectionMatrix()}},200);}
function printResearchReport(){
  const mask=currentMask,stats=mask&&mask.regionStats;
  const win=window.open('','_blank','width=900,height=700');if(!win){alert('Allow pop-ups to print/export the report.');return;}
  const safe=(x)=>String(x).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  win.document.write('<!doctype html><html><head><title>NeuroScope 3D Research Report</title><style>body{font:14px Arial,sans-serif;color:#18212b;margin:34px}h1{color:#123d52}h2{margin-top:26px;border-bottom:1px solid #ccd6df;padding-bottom:6px}.meta{color:#4c6174;line-height:1.7}.note{background:#fff6dc;border:1px solid #e7d18a;padding:12px;margin-top:18px}table{width:100%;border-collapse:collapse}td,th{padding:10px;border:1px solid #ccd6df;text-align:left}</style></head><body>');
  win.document.write('<h1>NeuroScope 3D · Research Summary</h1><div class="meta">Generated: '+new Date().toLocaleString()+'<br>Purpose: research/education prototype, not for clinical diagnosis.</div><h2>Input data</h2><p class="meta">'+(currentVolume?'MRI volume: '+safe(currentVolume.name)+' · dimensions '+currentVolume.dims.join(' × ')+' · voxel spacing '+currentVolume.spacing.map(x=>x.toFixed(3)).join(', ')+' mm':'No MRI volume parsed')+'<br>'+(mask?'Segmentation mask: '+safe(mask.name)+' · dimensions '+mask.dims.join(' × '):'No segmentation mask loaded')+'</p><h2>Mask volume measurements</h2>');
  if(stats){win.document.write('<table><tr><th>Region</th><th>Volume (mL)</th><th>Label convention</th></tr><tr><td>Whole tumour (WT)</td><td>'+stats.wt.toFixed(3)+'</td><td>Labels 1, 2, 4</td></tr><tr><td>Tumour core (TC)</td><td>'+stats.tc.toFixed(3)+'</td><td>Labels 1, 4</td></tr><tr><td>Enhancing tumour (ET)</td><td>'+stats.et.toFixed(3)+'</td><td>Label 4</td></tr></table>');}else{win.document.write('<p>No mask-based volume measurements available.</p>');}
  win.document.write('<h2>Model provenance</h2><p>AI inference is not connected in this frontend. No model name, prediction, Dice score, or sensitivity is claimed.</p><div class="note"><b>Limitations:</b> Volume calculations depend on correct mask labels and header spacing. Matching dimensions and spacing does not prove spatial registration. This report is not a medical diagnosis or treatment recommendation.</div><p>Use the browser print dialog and choose “Save as PDF” to export this report.</p><script>window.onload=()=>window.print();<\/script></body></html>');win.document.close();
}

const pages=['Dashboard','New Scan','MRI Viewer','Measurements','Reports','Settings','About'];
function showPage(name){
  window.scrollTo({top:0,behavior:window.matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'});
 pages.forEach(p=>document.getElementById(p).classList.toggle('hidden',p!==name));
 document.querySelectorAll('.nav button').forEach(b=>b.classList.toggle('active',b.dataset.page===name));
 document.getElementById('breadcrumb').textContent=name==='Dashboard'?'Clinical dashboard':name;
  if(name==='Dashboard' && overviewRenderer){ const host=document.getElementById('overviewBrainCanvas'); if(host){const w=Math.max(host.clientWidth,1),h=Math.max(host.clientHeight,1);overviewRenderer.setSize(w,h,false);overviewCamera.aspect=w/h;overviewCamera.updateProjectionMatrix();} }
  if(name==='MRI Viewer') { if(!brainRenderer) initBrain3D(); else { const host=document.getElementById('brain3dCanvas'); if(host && brainRenderer) { const w=Math.max(host.clientWidth,1),h=Math.max(host.clientHeight,1); brainRenderer.setSize(w,h,false); brainCamera.aspect=w/h; brainCamera.updateProjectionMatrix(); } } }
}
document.querySelectorAll('.nav button').forEach(b=>b.addEventListener('click',()=>showPage(b.dataset.page)));
const sequences=[['T1','Structural anatomy'],['T1Gd','Contrast-enhanced T1'],['T2','Fluid-sensitive imaging'],['FLAIR','Lesion-sensitive imaging']];
const selected={};
function renderUploads(){
 document.getElementById('uploadGrid').innerHTML=sequences.map(([key,desc])=>`
 <div class="upload-card"><h3>${key}</h3><p>${desc}</p>
 <input id="file-${key}" type="file" accept=".nii,.gz,.nii.gz" hidden onchange="chooseFile('${key}',this)">
 <button class="drop" onclick="document.getElementById('file-${key}').click()">♧<strong>${selected[key]?escapeHTML(selected[key].name):'Choose a file'}</strong><span>${selected[key]?'Selected':'Select .nii or .nii.gz'}</span></button>
 ${selected[key]?'<p class="file-name">'+escapeHTML(selected[key].name)+'</p>':''}
 </div>`).join('');
 document.getElementById('fileCount').textContent=Object.keys(selected).length+' / 4 selected';
 document.getElementById('analyzeBtn').disabled=Object.keys(selected).length!==4;
}
function escapeHTML(s){return s.replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))}
function chooseFile(key,input){
  const f=input.files[0];if(!f)return;
  if(!/\.nii(\.gz)?$/i.test(f.name)){
    document.getElementById('uploadMessage').textContent='Choose a .nii or .nii.gz file.';
    input.value='';return;
  }
  if(f.size===0){
    document.getElementById('uploadMessage').textContent='This file is empty. Choose another file.';
    input.value='';return;
  }
  if(f.size>1024*1024*1024){
    document.getElementById('uploadMessage').textContent='File exceeds the 1 GB limit.';
    input.value='';return;
  }
  selected[key]=f;
  document.getElementById('uploadMessage').textContent='Selected locally. Basic extension and size checks passed.';
  renderUploads();
  validateSelectedFiles();
}
function clearFiles(){
  Object.keys(selected).forEach(k=>delete selected[k]);
  renderUploads();
  document.getElementById('uploadMessage').textContent='Selected files cleared.';
  validateSelectedFiles();
}
function validateSelectedFiles(){
  const list=document.getElementById('validationList');
  const summary=document.getElementById('validationSummary');
  if(!list)return;
  const keys=['T1','T1Gd','T2','FLAIR'];
  const items=[];
  keys.forEach(key=>{
    const f=selected[key];
    if(!f) items.push({kind:'warn',text:key+': waiting for a file.'});
    else {
      const valid=/\.nii(\.gz)?$/i.test(f.name)&&f.size>0&&f.size<=1024*1024*1024;
      items.push({kind:valid?'pass':'fail',text:key+': '+(valid?'file name and size look acceptable':'file needs attention')+' ('+formatBytes(f.size)+').'});
    }
  });
  const files=keys.map(k=>selected[k]).filter(Boolean);
  if(files.length===4){
    const namesMatch=files.every(f=>/\.nii(\.gz)?$/i.test(f.name));
    items.push({kind:namesMatch?'pass':'fail',text:'All four sequence slots are filled.'});
    items.push({kind:'warn',text:'Cross-file dimensions, affine/orientation, voxel spacing, and image contents are not checked in this frontend.'});
    const sameSize=files.every(f=>f.size===files[0].size);
    items.push({kind:'warn',text:sameSize?'All files have equal byte size, but this does not prove they are aligned.':'File sizes differ; this can be normal, but a backend must validate compatibility.'});
  }
  list.innerHTML=items.map(it=>'<div class="validation-item '+it.kind+'"><span class="v-icon">'+(it.kind==='pass'?'✓':it.kind==='fail'?'✕':'!')+'</span><span>'+escapeHTML(it.text)+'</span></div>').join('');
  summary.textContent=files.length===4
    ? 'Basic checks complete. These checks do not validate NIfTI headers or prove the four volumes are registered.'
    : 'Select all four sequences to complete basic checks ('+files.length+'/4 selected).';
}
function formatBytes(bytes){
  if(bytes<1024*1024)return (bytes/1024).toFixed(0)+' KB';
  return (bytes/(1024*1024)).toFixed(1)+' MB';
}
let analysisTimerIds=[];
function runDemo(){
  if(Object.keys(selected).length!==4)return;
  validateSelectedFiles();
  const overlay=document.getElementById('analysisOverlay');
  overlay.classList.add('open');
  document.getElementById('analysisClose').style.display='none';
  document.getElementById('analysisTitle').textContent='Preparing demo analysis';
  document.getElementById('analysisDescription').textContent='Showing the intended processing workflow for your presentation.';
  const steps=[...document.querySelectorAll('.analysis-step')];
  steps.forEach(s=>{s.classList.remove('active','done');s.querySelector('.step-dot').textContent=String(Number(s.dataset.step)+1)});
  const stages=[
    {pct:18,label:'FILE CHECKS',title:'Validating selected files',desc:'Basic filename and size checks only.'},
    {pct:42,label:'PREPROCESSING',title:'Preprocessing stage',desc:'This stage is simulated; no image data is processed.'},
    {pct:72,label:'MODEL INFERENCE',title:'AI segmentation stage',desc:'The AI model is not connected in this frontend demo.'},
    {pct:100,label:'VIEWER READY',title:'Demo workspace ready',desc:'Opening the illustrative MRI viewer.'}
  ];
  document.getElementById('analysisProgress').style.width='0%';
  document.getElementById('analysisPercent').textContent='0%';
  document.getElementById('analysisStage').textContent='DEMO WORKFLOW';
  stages.forEach((stage,i)=>{
    const id=setTimeout(()=>{
      steps.forEach((s,j)=>{
        s.classList.toggle('active',j===i);
        if(j<i){s.classList.add('done');s.querySelector('.step-dot').textContent='✓'}
      });
      document.getElementById('analysisProgress').style.width=stage.pct+'%';
      document.getElementById('analysisPercent').textContent=stage.pct+'%';
      document.getElementById('analysisStage').textContent=stage.label;
      document.getElementById('analysisTitle').textContent=stage.title;
      document.getElementById('analysisDescription').textContent=stage.desc;
      if(i===stages.length-1){
        steps[i].classList.remove('active');steps[i].classList.add('done');
        steps[i].querySelector('.step-dot').textContent='✓';
        document.getElementById('analysisClose').style.display='block';
        document.getElementById('uploadMessage').textContent='Demo workflow complete. No AI model was run. You can open the viewer and load a sequence locally.';
      }
    },i*850);
    analysisTimerIds.push(id);
  });
}
function closeAnalysis(){
  document.getElementById('analysisOverlay').classList.remove('open');
  showPage('MRI Viewer');
}
function updateLinkedSlices(value){
  const n=Number(value);
  const position=document.getElementById('slicePosition');
  if(position)position.textContent='Position: '+n+' / 100';
  document.querySelectorAll('.slice').forEach((slice,i)=>{
    const h=slice.querySelector('.crosshair-h'),v=slice.querySelector('.crosshair-v');
    if(h)h.style.top=(22+(n*0.56)+(i===1?4:0))+'%';
    if(v)v.style.left=(24+(n*0.52)+(i===2?5:0))+'%';
  });
}
function toggleUncertainty(on){
  const legend=document.getElementById('uncertaintyLegend');
  if(legend)legend.classList.toggle('visible',on);
  document.querySelectorAll('.uncertainty-blob').forEach(el=>el.classList.toggle('visible',on));
}
function downloadReport(){
 const st=currentMask&&currentMask.regionStats;
 const report=`NEUROSCOPE 3D — RESEARCH SUMMARY\nGenerated: ${new Date().toLocaleString()}\nMode: Browser-side NIfTI viewer; AI inference is not connected\n\nMRI volume: ${currentVolume?currentVolume.name+' ('+currentVolume.dims.join(' x ')+')':'Not parsed'}\nSegmentation mask: ${currentMask?currentMask.name:'Not loaded'}\n${st?`\nMask-based volumes (verify BraTS label convention):\nWT: ${st.wt.toFixed(3)} mL (labels 1,2,4)\nTC: ${st.tc.toFixed(3)} mL (labels 1,4)\nET: ${st.et.toFixed(3)} mL (label 4)\nVoxel spacing: ${st.spacing.map(x=>x.toFixed(4)).join(', ')} mm\n`: '\nNo mask-derived measurements available.\n'}\nNo AI segmentation prediction or evaluation metric is claimed.\nDimensions/spacing checks do not prove anatomical registration.\nFor research/education only; not for clinical decisions.\n`;
 const url=URL.createObjectURL(new Blob([report],{type:'text/plain;charset=utf-8'}));
 const a=document.createElement('a');a.href=url;a.download='NeuroScope-Research-Report.txt';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
function toggleRegion(key,on){
  if(!tumourGroup)return;
  const indices={wt:[0,1],tc:[2,3],et:[4,5]}[key]||[];
  indices.forEach(i=>{if(tumourGroup.children[i])tumourGroup.children[i].visible=on;});
}
renderUploads();
validateSelectedFiles();
if(!window.nifti){const ns=document.getElementById('niftiStatus');if(ns)ns.textContent='NIfTI library is not loaded yet. Connect to the internet or bundle the library locally.';}
updateLinkedSlices(50);
initBrain3D();
initOverviewBrain();
</script>
<script>
// NeuroScope 3D — frontend ↔ backend connector.
// Load AFTER the main inline <script> in index.html.
const API_BASE = '';

function setBackendStatus(online) {
  const badge = document.querySelector('.status');
  if (badge) badge.lastChild.textContent = online ? 'BACKEND ONLINE' : 'DEMO READY';
  const regions = document.querySelectorAll('#Settings .region');
  if (regions[1]) {
    const p = regions[1].querySelector('p');
    if (p) p.textContent = online ? 'Connected — ' + API_BASE : 'Not connected — start the backend (uvicorn main:app --reload)';
  }
}

async function checkBackend() {
  try {
    const r = await fetch(API_BASE + '/health', { cache: 'no-store' });
    setBackendStatus(r.ok);
  } catch (e) {
    setBackendStatus(false);
  }
}

// Replace the simulated analysis with a real upload to the backend.
window.runDemo = async function runDemo() {
  if (Object.keys(selected).length !== 4) return;
  validateSelectedFiles();

  const overlay = document.getElementById('analysisOverlay');
  const title = document.getElementById('analysisTitle');
  const desc = document.getElementById('analysisDescription');
  const bar = document.getElementById('analysisProgress');
  const pct = document.getElementById('analysisPercent');
  const stage = document.getElementById('analysisStage');
  const closeBtn = document.getElementById('analysisClose');
  const steps = [...document.querySelectorAll('.analysis-step')];

  overlay.classList.add('open');
  closeBtn.style.display = 'none';
  steps.forEach((s, i) => {
    s.classList.remove('active', 'done');
    s.querySelector('.step-dot').textContent = String(i + 1);
  });
  const setStep = (i) =>
    steps.forEach((s, j) => {
      s.classList.toggle('active', j === i);
      if (j < i) {
        s.classList.add('done');
        s.querySelector('.step-dot').textContent = '✓';
      }
    });
  const setProgress = (n, label) => {
    bar.style.width = n + '%';
    pct.textContent = n + '%';
    stage.textContent = label;
  };

  title.textContent = 'Uploading to backend';
  desc.textContent = 'Sending the four MRI sequences to the NeuroScope backend.';
  setStep(0);
  setProgress(15, 'UPLOADING');

  const form = new FormData();
  form.append('t1', selected['T1']);
  form.append('t1gd', selected['T1Gd']);
  form.append('t2', selected['T2']);
  form.append('flair', selected['FLAIR']);

  try {
    const res = await fetch(API_BASE + '/api/cases', { method: 'POST', body: form });
    setProgress(55, 'VALIDATING');
    setStep(1);
    if (!res.ok) {
      let detail = res.statusText;
      try { detail = (await res.json()).detail || detail; } catch (_) {}
      throw new Error(detail);
    }
    const data = await res.json();

    setStep(2);
    setProgress(80, 'MODEL (NOT CONNECTED)');
    await new Promise((r) => setTimeout(r, 500));
    setStep(3);
    setProgress(100, 'VIEWER READY');
    steps.forEach((s) => { s.classList.remove('active'); s.classList.add('done'); s.querySelector('.step-dot').textContent = '✓'; });

    title.textContent = 'Case ' + data.case_id + ' received';
    desc.textContent = 'Backend stored ' + data.sequences.length + ' sequences. AI segmentation is not connected yet.';
    document.getElementById('uploadMessage').textContent =
      'Uploaded as ' + data.case_id + '. You can open the viewer and load a sequence locally.';
    closeBtn.style.display = 'block';
    setBackendStatus(true);
  } catch (err) {
    const offline = err instanceof TypeError;
    title.textContent = 'Upload failed';
    desc.textContent = offline
      ? 'Could not reach the backend at ' + API_BASE + '. Start it with: uvicorn main:app --reload'
      : 'Backend error: ' + err.message;
    stage.textContent = 'ERROR';
    closeBtn.textContent = 'Close';
    closeBtn.style.display = 'block';
    closeBtn.onclick = () => {
      overlay.classList.remove('open');
      closeBtn.onclick = closeAnalysis;
      closeBtn.textContent = 'Close and view demo';
    };
    if (offline) setBackendStatus(false);
  }
};

// Honest labelling now that files go to the local backend.
const demoBox = document.querySelector('.demo');
if (demoBox) demoBox.innerHTML = '<b>⚡ DEMO MODE</b>Uploads go to your local backend only.';

checkBackend();
setInterval(checkBackend, 15000);

</script>
</body>
</html>'''
