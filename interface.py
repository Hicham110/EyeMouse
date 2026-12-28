"""Fenêtre Iris. Le moteur provient exclusivement de 01_EyeMouse.ipynb."""
from pathlib import Path
import json
import tkinter as tk
from tkinter import messagebox
from PIL import Image, ImageTk
import argparse
import ctypes

# Charger uniquement les cellules de définition du carnet local de confiance.
def charger_moteur():
    fichier = Path(__file__).resolve().with_name("01_EyeMouse.ipynb")
    carnet = json.loads(fichier.read_text(encoding="utf-8-sig"))
    for numero, cellule in enumerate(carnet["cells"],1):
        if cellule["cell_type"]=="code" and "moteur" in cellule["metadata"].get("tags",[]):
            code = "".join(cellule["source"])
            exec(compile(code, f"{fichier.name} / cellule {numero}", "exec"), globals())

if __name__ == "__main__":
    ctypes.windll.user32.SetProcessDPIAware()
charger_moteur()

BG, PANEL, INK, MINT = "#0b1424", "#142339", "#edf4ff", "#58e2be"
LABELS = {"click":"Clic gauche", "rightClick":"Clic droit", "doubleClick":"Double-clic"}


class Dashboard(Moteur):
    def __init__(self, root, index, smoke=False, hd=False, yolo=False):
            self.root, self.smoke = root, smoke
            self.size = np.array(pyautogui.size())
            self.cfg = GESTURES.copy()
            self.preferences = ROOT/"data/motion.json"
            try:
                prefs = json.loads(self.preferences.read_text())
                speed = min(100,max(10,int(prefs["speed"])))
                dead = min(40,max(0,int(prefs["dead"])))
            except (OSError,ValueError,TypeError,KeyError,OverflowError):
                speed,dead = 45,14
            self.speed = tk.IntVar(root,speed)
            self.dead = tk.IntVar(root,dead)
            self.save_job = None
            self.speed_key = 0
            self.filter_name = tk.StringVar(value="One Euro")
            self.compensate = tk.BooleanVar(value=True)
            self.auto = tk.BooleanVar(value=False)
            self.adaptive = tk.BooleanVar(value=True)
            self.bar = None
            self.yolo = yolo
            self.hybrid = tk.BooleanVar(root,yolo)
            self.arm_after_calibration = False
            self.comparison = {}
            self.mouse = Mouse()
            self.cal = self.overlay = self.last = None
            self.frames = self.fps = self.tracked = self.drawn = 0
            self.reset()
            root.title("Iris  /  YOLO NeuroEye" if yolo else "Iris  /  Contrôle oculaire")
            root.configure(bg=BG)
            root.geometry("1100x700")
            root.minsize(800,580)
            root.protocol("WM_DELETE_WINDOW", self.close)
            root.bind("<Escape>", lambda e:self.pause())
            def label(parent, text, size=11, color=INK, bg=BG):
                return tk.Label(parent, text=text, font=("Segoe UI",size),
                                bg=bg, fg=color, anchor="w", justify="left")
            top = tk.Frame(root,bg=BG)
            top.pack(fill="x",padx=24,pady=14)
            label(top,"IRIS   /   MediaPipe",16).pack(side="left")
            tk.Checkbutton(top,text="+ YOLO Pose",variable=self.hybrid,command=self.switch_method,
                           bg=BG,fg=MINT,selectcolor=PANEL,activebackground=BG,
                           activeforeground=INK,font=("Segoe UI",10,"bold")).pack(side="left",padx=8)
            tk.Button(top,text="Comparer",command=self.compare,bg=PANEL,fg=INK,
                      relief="flat",padx=8,pady=6).pack(side="left")
            tk.Button(top,text="Recentrer",command=lambda:self.begin(1),
                      bg=PANEL,fg=MINT,relief="flat",padx=9,pady=6).pack(side="left",padx=5)
            self.mode = label(top,"SIMULATION",12,MINT)
            self.mode.pack(side="right")
            tk.Button(top,text="Précision 9 + 5",command=lambda:self.begin(14),
                      bg=MINT,fg=BG,relief="flat",padx=12,pady=6,
                      font=("Segoe UI",10,"bold")).pack(side="right",padx=16)
            foot = tk.Frame(root,bg=BG)
            foot.pack(side="bottom", fill="x",padx=24,pady=14)
            self.note = label(foot,"Initialisation de la webcam…",11,MINT)
            self.note.pack(fill="x",pady=8)
            self.note.configure(wraplength=745)
            sliders = tk.Frame(foot,bg=BG)
            sliders.pack(fill="x",pady=2)
            self.readouts = []
            for name,var,lo,hi,step in [("Vitesse",self.speed,10,100,5),
                                        ("Anti-tremblement",self.dead,0,40,1)]:
                label(sliders,name).pack(side="left",padx=4)
                tk.Scale(sliders,variable=var,from_=lo,to=hi,resolution=step,
                         orient="horizontal",length=130,width=9,sliderlength=16,
                         showvalue=False,bg=BG,fg=INK,troughcolor=PANEL,
                         activebackground=MINT,highlightthickness=0).pack(
                             side="left",fill="x",expand=True,padx=4)
                readout = label(sliders,"",10,MINT)
                readout.config(width=6)
                readout.pack(side="left")
                self.readouts.append(readout)
            self.refresh_motion()
            for var in (self.speed,self.dead):
                var.trace_add("write",self.change_motion)
            tools = tk.Frame(foot,bg=BG)
            tools.pack(fill="x",pady=4)
            label(tools,"Filtre  ").pack(side="left")
            tk.OptionMenu(tools,self.filter_name,"One Euro","Kalman","EMA",
                          command=lambda _:self.pause("Filtre changé • simulation")).pack(side="left")
            for name,var in [("Compensation tête",self.compensate),
                             ("Sensibilité adaptative",self.adaptive),("Recalage auto",self.auto)]:
                tk.Checkbutton(tools,text=name,variable=var,command=self.pause,
                               bg=BG,fg=INK,selectcolor=PANEL,activebackground=PANEL,
                               activeforeground=INK).pack(side="left",padx=6)
            tk.Button(tools,text="Ajuster les bords",command=lambda:self.begin(3),
                      bg=PANEL,fg=MINT,relief="flat",padx=9,pady=5).pack(side="right")
            buttons = [("Calibrer · 5",lambda:self.begin(5)),("Calibrer · 9",lambda:self.begin(9)),
                       ("16 points",lambda:self.begin(16)),("Évaluer",lambda:self.begin(0)),("Activer la souris",self.arm),
                       ("Pause · Échap",self.pause),("Quitter",self.close)]
            for i,(title,cmd) in enumerate(buttons):
                button = tk.Button(foot,text=title,command=cmd,bg=MINT if i==4 else PANEL,
                          fg=BG if i==4 else INK,relief="flat",pady=9,
                          font=("Segoe UI",10,"bold"))
                button.pack(side="left",expand=True,fill="x",padx=2)
                if i==4:
                    self.arm_button = button
            side = tk.Frame(root,bg=PANEL,padx=18,pady=14)
            side.pack(side="right",fill="y",padx=(12,24))
            label(side,"SUIVI EN DIRECT",10,MINT,PANEL).pack(fill="x")
            self.stats = label(side,"En attente",11,INK,PANEL)
            self.stats.pack(fill="x",pady=10)
            self.map = tk.Canvas(side,width=220,height=112,bg=BG,highlightthickness=0)
            self.map.pack()
            self.map.create_line(110,0,110,112,fill=PANEL)
            self.map.create_line(0,56,220,56,fill=PANEL)
            self.dot = self.map.create_oval(-10,-10,-2,-2,fill=MINT)
            self.event = label(side,"Aucun geste",11,MINT,PANEL)
            self.event.pack(fill="x",pady=10)
            label(side,"Échap suspend le contrôle.\nFermez les deux yeux\n1,5 s pour le suspendre.",10,INK,PANEL).pack(fill="x")
            self.preview = label(root,"Caméra en cours de démarrage…",12,INK,PANEL)
            self.preview.pack(fill="both",expand=True,padx=(24,0))
            self.preview.configure(anchor="center")
            self.source = (index,hd,yolo)
            self.load_profile()
            self.lost = None
            self.pending = False
            self.retries = 0
            self.health = Health()
            self.stream = Stream(*self.source)
            self.fresh = None
            self.repaint = None
            root.after(15,self.poll)
            if smoke:
                root.after(80000 if yolo else 18000,self.close)

    def switch_method(self):
            enabled = self.hybrid.get()
            self.pause()
            if enabled and (not (ROOT/"models/neuroeye.pt").is_file() or not find_spec("ultralytics")):
                self.hybrid.set(self.yolo)
                self.note.config(text="YOLO indisponible. Vérifiez neuroeye.pt et lancez Demarrer.cmd.")
                return
            if self.stream:
                self.stream.close()
            self.yolo = enabled
            self.source = (*self.source[:2],enabled)
            self.load_profile()
            self.frames = self.fps = self.tracked = self.drawn = self.retries = 0
            self.last = self.fresh = self.repaint = None
            self.health = Health()
            name = "MediaPipe + YOLO Pose" if enabled else "MediaPipe"
            self.root.title("Iris  /  "+name)
            self.stats.config(text="Chargement…")
            self.event.config(text="Aucun geste")
            self.map.coords(self.dot,-10,-10,-2,-2)
            self.preview.configure(image="",text="Démarrage de "+name+"…")
            self.note.config(text=name+(" • Profil chargé" if self.cal else " • Calibrez cette méthode"))
            self.stream = Stream(*self.source)

    def compare(self):
            self.pause()
            lines = ["Dernières évaluations de cette session", ""]
            for method,name in [(False,"MediaPipe"),(True,"MediaPipe + YOLO Pose")]:
                lines.append(name)
                if method not in self.comparison:
                    lines.append("Calibrez cette méthode puis cliquez sur Évaluer.\n")
                    continue
                settings,m = self.comparison[method]
                if method and m.get("shared"):
                    lines.append("Correction YOLO limitée sur le profil MediaPipe")
                lines.extend([f"{settings[0]} points • {settings[1]}",
                              f"Erreur moyenne {m['erreur_px']} px • Dispersion {m['dispersion_px']} px",
                              f"Suivi {m['suivi_pct']} % • {m['fps']} FPS\n"])
            if len(self.comparison)==2 and self.comparison[False][0]!=self.comparison[True][0]:
                lines.append("Réglages différents. Répétez les essais avec les mêmes options.")
            else:
                lines.append("Gardez la même posture et le même éclairage pour les deux essais.")
            messagebox.showinfo("Comparer le suivi", "\n".join(lines),parent=self.root)

    def refresh_motion(self):
            self.readouts[0].config(text=f"{self.speed.get()} %")
            self.readouts[1].config(text=f"{self.dead.get()} px")

    def change_motion(self,*_):
            self.refresh_motion()
            if self.save_job:
                self.root.after_cancel(self.save_job)
            self.save_job = self.root.after(350,self.save_motion)

    def target(self):
            self.samples = []
            self.start = time.perf_counter()
            self.xy = self.targets[self.i]*(self.size-1)
            x,y = self.xy
            c = self.canvas
            c.delete("all")
            c.create_oval(x-20,y-20,x+20,y+20,outline=MINT,width=2)
            c.create_oval(x-6,y-6,x+6,y+6,fill=MINT)
            prompt = f"Fixez le point   {self.i+1} / {len(self.targets)}"
            if self.precise:
                prompt = (f"Mesure {self.i+1}/9" if self.i<9 else f"Réglage {self.i-8}/5") + "   •   Fixez le point, tête immobile"
            if self.aligning:
                prompt = ("Centre", "Bord gauche", "Bord droit")[self.i]+"   •   Regard naturel, tête immobile"
            if self.centering:
                prompt = "Fixez le centre • gardez la tête stable"
            self.message = c.create_text(self.size[0]/2,self.size[1]*.82,fill=INK,
                font=("Segoe UI",16),text=prompt+"    •    Échap pour annuler")

    def show_bar(self):
            h = self.hands
            self.repaint = None
            self.bar = tk.Toplevel(self.root,bg=BG)
            self.bar.overrideredirect(True)
            self.bar.attributes("-topmost",True)
            self.bar.geometry(f"{h.w}x{3*h.h}+{h.width-h.w}+{h.top}")
            self.controls = tk.Canvas(self.bar,bg=BG,highlightthickness=0)
            self.controls.pack(fill="both",expand=True)
            self.paint()

    def paint(self):
            h,c = self.hands,self.controls
            key = (h.paused,h.pick,h.enabled,self.mouse.dragging,h.zone,int(10*h.progress))
            if key==self.repaint:
                return
            self.repaint = key
            c.delete("all")
            names = ["Reprendre" if h.paused else "Pause",
                     "Déposer" if self.mouse.dragging else "Choisir objet" if h.pick else "Glisser",
                     "Clic auto ON" if h.enabled else "Clic auto OFF"]
            for i,zone in enumerate(("pause","drag","toggle")):
                y = i*h.h
                c.create_rectangle(0,y,h.w,y+h.h,fill=PANEL,outline=BG)
                if not h.paused or not i:
                    c.create_text(h.w/2,y+h.h/2,text=names[i],fill=INK,font=("Segoe UI",10))
                if h.zone==zone or (i==2 and h.zone=="point"):
                    c.create_rectangle(0,y+h.h-6,h.w*h.progress,y+h.h,fill=MINT)

    def close(self):
            self.mouse.stop()
            if self.save_job:
                self.root.after_cancel(self.save_job)
                self.save_motion()
            if self.stream:
                self.stream.close()
            if self.smoke:
                print(self.frames,"images",self.tracked,"avec yeux",round((self.frames-1)/(self.last-self.first),1) if self.frames>1 and self.last else 0,"FPS moyens")
            self.root.destroy()

    def open_targets(self):
        self.overlay = tk.Toplevel(self.root,bg=BG)
        self.overlay.geometry("+0+0")
        self.overlay.attributes("-fullscreen",True)
        self.overlay.protocol("WM_DELETE_WINDOW",self.pause)
        self.overlay.bind("<Escape>",lambda e:self.pause())
        self.canvas = tk.Canvas(self.overlay,bg=BG,highlightthickness=0)
        self.canvas.pack(fill="both",expand=True)
        self.target()

    def show_preview(self,frame,t,info,light,status):
        ms = (time.perf_counter()-t)*1000
        self.stats.config(text=f"{self.fps:.1f} FPS    •    {ms:.0f} ms\n{info}\nLumière   {light:.0f} / 255"+("\n"+status if status else ""))
        if not self.overlay and t-self.drawn > (.18 if self.mouse.active else .09):
            self.drawn = t
            im = Image.fromarray(cv2.cvtColor(cv2.flip(frame,1),cv2.COLOR_BGR2RGB))
            im.thumbnail((max(300,self.preview.winfo_width()),max(180,self.preview.winfo_height())))
            self.photo = ImageTk.PhotoImage(im)
            self.preview.config(image=self.photo,text="")

    def schedule_poll(self):
        self.root.after(12,self.poll)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--camera", type=int, default=0)
    parser.add_argument("--smoke", action="store_true", help="Test sans commande réelle")
    parser.add_argument('--hd', action='store_true')
    parser.add_argument("--yolo",action="store_true",help="Pupilles YOLO NeuroEye")
    parser.add_argument("--guide",action="store_true",help="Démarrer la calibration personnalisée")
    args = parser.parse_args()
    if args.yolo:
        from pathlib import Path
        if not (Path(__file__).resolve().parent/"models/neuroeye.pt").is_file():
            parser.error("Poids NeuroEye manquants")
    root = tk.Tk()
    app = Dashboard(root, args.camera, args.smoke, args.hd, args.yolo)
    if args.guide:
        def ready():
            if app.overlay or app.mouse.active:
                return
            if app.health.stable is not None and app.last and time.perf_counter()-app.last<.4:
                app.begin(14)
            elif time.monotonic()<deadline:
                root.after(300,ready)
            else:
                app.note.config(text="Cliquez sur Précision 9 + 5 quand les yeux sont visibles.")
        deadline = time.monotonic()+60
        root.after(700,ready)
    root.mainloop()
    if args.smoke and app.frames < 10:
        raise SystemExit("Moins de 10 images traitées")


if __name__ == "__main__":
    main()
