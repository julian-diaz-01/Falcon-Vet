import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk
import base64
import json
import os
import threading
import urllib.request
from datetime import datetime
import io

api_key = "TU_CLAVE_DE_OPENROUTER_AQUI"
HISTORIAL_FILE = "historial/historial.json"

BG_DARK      = "#0D0F14"
BG_PANEL     = "#141720"
BG_CARD      = "#1C2030"
ACCENT       = "#C8A84B"
ACCENT2      = "#4B8EC8"
TEXT_PRI     = "#E8EAF0"
TEXT_SEC     = "#7A8099"
OK_COLOR     = "#4CAF72"
WARN_COLOR   = "#E8A838"
DANGER_COLOR = "#E84B4B"

def cargar_historial():
    if os.path.exists(HISTORIAL_FILE):
        with open(HISTORIAL_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

def guardar_historial(historial):
    os.makedirs("historial", exist_ok=True)
    with open(HISTORIAL_FILE, "w", encoding="utf-8") as f:
        json.dump(historial, f, ensure_ascii=False, indent=2)

def analizar_imagen(ruta_imagen, callback):
    def _run():
        try:
            with open(ruta_imagen, "rb") as f:
                datos = f.read()
            b64 = base64.b64encode(datos).decode("utf-8")
            ext = ruta_imagen.lower().split(".")[-1]
            media_map = {"jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png", "webp": "image/webp"}
            media_type = media_map.get(ext, "image/jpeg")
            prompt = """Eres FalconVet, un veterinario experto en ganado bovino de Colombia (cebu, brahman, angus, etc.).

Comienza tu respuesta SIEMPRE con: "Segun el analisis realizado, se ha observado lo siguiente:"

1. CONDICION CORPORAL: esta flaca, normal u obesa? (responde en maximo 1 linea simple)
2. POSTURA: se ve bien parada o tiene algo raro? (1 linea simple)
3. CABEZA: ojos y nariz se ven bien o hay algo extrano? (1 linea simple)
4. PELAJE: se ve sano o tiene zonas raras? (1 linea simple)
5. ACTITUD: se ve activa o decaida? (1 linea simple)
6. DIAGNOSTICO: en palabras simples, que podria tener? Menciona solo si hay algo claro.
7. RECOMENDACIONES: maximo 2 cosas concretas que debe hacer el ganadero.

Usa palabras simples que entienda cualquier ganadero colombiano. Evita terminos medicos complejos.

IMPORTANTE: Se consistente y objetivo. Basa tu diagnostico SOLO en lo que ves claramente en la imagen. Si el animal se ve saludable di NORMAL. Solo di PRECAUCION o URGENTE si hay sintomas MUY claros y evidentes.

En la ultima linea escribe EXACTAMENTE una de estas palabras: NORMAL | PRECAUCION | URGENTE

1. CONDICION CORPORAL (escala 1-5): esta flaca, normal u obesa? se ven huesos o costillas?
2. POSTURA: esta de pie o caida? tiene cojera? esta alejada del grupo?
3. CABEZA: ojos (claros/opacos/secrecion), nariz (limpia/moco/costras), boca (llagas/saliva excesiva)
4. PELAJE Y PIEL: brillante u opaco? zonas sin pelo, costras o parasitos?
5. VIENTRE Y UBRE: hinchazón abdominal? ubre inflamada o asimetrica?
6. ACTITUD: alerta, decaida o agresiva? parece sin comer o con dolor?
7. DIAGNOSTICO: indica si podria tener fiebre aftosa, mastitis, parasitosis, neumonia bovina, tristeza bovina, timpanismo u otra enfermedad comun en Casanare.
8. RECOMENDACIONES: que debe hacer el ganadero ahora mismo de forma clara y practica.

IMPORTANTE: Se consistente y objetivo. Basa tu diagnostico SOLO en lo que ves claramente en la imagen. Si el animal se ve saludable di NORMAL. Solo di PRECAUCION o URGENTE si hay sintomas MUY claros y evidentes.
En la ultima linea escribe EXACTAMENTE una de estas palabras: NORMAL | PRECAUCION | URGENTE"""
            payload = json.dumps({
                "model": "openrouter/auto",
                "messages": [{"role": "user", "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": f"data:{media_type};base64,{b64}"}}
                ]}],
                "max_tokens": 1000
            }).encode("utf-8")
            req = urllib.request.Request(
                "https://openrouter.ai/api/v1/chat/completions",
                data=payload,
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {API_KEY}",
                    "HTTP-Referer": "https://falconvet.app",
                    "X-Title": "FalconVet"
                },
                method="POST"
            )
            with urllib.request.urlopen(req, timeout=60) as resp:
                result = json.loads(resp.read().decode("utf-8"))
            callback(result["choices"][0]["message"]["content"], None)
        except Exception as e:
            callback(None, str(e))
    threading.Thread(target=_run, daemon=True).start()


def analizar_con_preguntas(ruta_imagen, resultado_foto, respuestas_extra, callback):
    def _run():
        try:
            with open(ruta_imagen, "rb") as f:
                datos = f.read()
            b64 = base64.b64encode(datos).decode("utf-8")
            ext = ruta_imagen.lower().split(".")[-1]
            media_map = {"jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png", "webp": "image/webp"}
            media_type = media_map.get(ext, "image/jpeg")
            info_ganadero = "\n".join([f"  - {preg}: {resp}" for preg, resp in respuestas_extra.items()])
            prompt_refinado = f"""Eres FalconVet, veterinario experto en ganado bovino de Colombia (Casanare, Llanos Orientales).

Ya realizaste un analisis fotografico inicial que arrojo:
---
{resultado_foto}
---

Ahora el ganadero respondio preguntas complementarias:
{info_ganadero}

Con TODA esta informacion (foto + datos del ganadero), actualiza el diagnostico:

Comienza con: "DIAGNOSTICO COMPLEMENTARIO (foto + informacion del ganadero):"

1. CONDICION CORPORAL: (1 linea)
2. POSTURA Y MOVILIDAD: (1 linea, considera lo que dijo el ganadero)
3. CABEZA: (1 linea)
4. PELAJE: (1 linea)
5. SENALES CLINICAS REPORTADAS: resume lo mas importante de las respuestas del ganadero
6. DIAGNOSTICO ACTUALIZADO: que tiene el animal? Se mas especifico ahora que tienes mas datos.
7. URGENCIA: debe llamar al veterinario HOY, esta semana, o puede esperar?
8. ACCIONES INMEDIATAS: maximo 3 pasos concretos para el ganadero ahora mismo.

Usa lenguaje simple para ganaderos colombianos. Sin tecnicismos.

En la ultima linea escribe EXACTAMENTE una de estas palabras: NORMAL | PRECAUCION | URGENTE"""
            payload = json.dumps({
                "model": "openrouter/auto",
                "messages": [{"role": "user", "content": [
                    {"type": "text", "text": prompt_refinado},
                    {"type": "image_url", "image_url": {"url": f"data:{media_type};base64,{b64}"}}
                ]}],
                "max_tokens": 1200
            }).encode("utf-8")
            req = urllib.request.Request(
                "https://openrouter.ai/api/v1/chat/completions",
                data=payload,
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {API_KEY}",
                    "HTTP-Referer": "https://falconvet.app",
                    "X-Title": "FalconVet"
                },
                method="POST"
            )
            with urllib.request.urlopen(req, timeout=60) as resp:
                result = json.loads(resp.read().decode("utf-8"))
            callback(result["choices"][0]["message"]["content"], None)
        except Exception as e:
            callback(None, str(e))
    threading.Thread(target=_run, daemon=True).start()


_IMG_REF_B64 = (
    "/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAAgGBgcGBQgHBwcJCQgKDBQNDAsLDBkSEw8UHRofHh0a"
    "HBwgJC4nICIsIxwcKDcpLDAxNDQ0Hyc5PTgyPC4zNDL/2wBDAQkJCQwLDBgNDRgyIRwhMjIyMjIy"
    "MjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjL/wAARCAGQAlgDASIA"
    "AhEBAxEB/8QAHwAAAQUBAQEBAQEAAAAAAAAAAAECAwQFBgcICQoL/8QAtRAAAgEDAwIEAwUFBAQA"
    "AAF9AQIDAAQRBRIhMUEGE1FhByJxFDKBkaEII0KxwRVS0fAkM2JyggkKFhcYGRolJicoKSo0NTY3"
    "ODk6Q0RFRkdISUpTVFVWV1hZWmNkZWZnaGlqc3R1dnd4eXqDhIWGh4iJipKTlJWWl5iZmqKjpKWm"
    "p6ipqrKztLW2t7i5usLDxMXGx8jJytLT1NXW19jZ2uHi4+Tl5ufo6erx8vP09fb3+Pn6/8QAHwEA"
    "AwEBAQEBAQEBAQAAAAAAAAECAwQFBgcICQoL/8QAtREAAgECBAQDBAcFBAQAAQJ3AAECAxEEBSEx"
    "BhJBUQdhcRMiMoEIFEKRobHBCSMzUvAVYnLRChYkNOEl8RcYGRomJygpKjU2Nzg5OkNERUZHSElK"
    "U1RVVldYWVpjZGVmZ2hpanN0dXZ3eHl6goOEhYaHiImKkpOUlZaXmJmaoqOkpaanqKmqsrO0tba3"
    "uLm6wsPExcbHyMnK0tPU1dbX2Nna4uPk5ebn6Onq8vP09fb3+Pn6/9oADAMBAAIRAxEAPwDhVnjM"
    "hEgAJFMYpEjuRkk/e9KYyq0uGYZA4x0NMKFvk2OQT1HSvPtYL3HySiZVycJ6dzVeWHy/3iNkLyAe"
    "9SXWmTr5M7AxRt0JpREfN4bIHfFaJroKz6lR5CX3OQAMZPpUqzxeXtWRg4OACO1OMTebhomIzk8d"
    "q0jaQ38Z8oJGUwMkYNDmlZBy3Klpe/Z1aOYb0PP0qV5/MtgJVcIfu8flVgaLHtYeZ5oxncOOaa6O"
    "yInlsSDtCVnKcW9B8rRLBBE7xSEDGMYq3OkmcR/KMZBJ60sMcUNu6FGLjDDAqC4ulWAtwMj5VPrW"
    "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"
    "mVQ8kZLfwAFlwfcdaKYWP//Z"
)


def cargar_imagen_referencia(canvas, w, h):
    datos = base64.b64decode(_IMG_REF_B64)
    try:
        img = Image.open(io.BytesIO(datos)).convert("RGB")
        img = img.resize((w, h), Image.LANCZOS)
        canvas._photo_ref = ImageTk.PhotoImage(img)
        canvas.create_image(0, 0, anchor="nw", image=canvas._photo_ref)
    except Exception:
        canvas.create_rectangle(10, 10, w-10, h-10, outline=ACCENT, width=2, dash=(6,4))
        canvas.create_text(w//2, h//2,
                           text="Ejemplo de foto correcta\n\nAnimal de LADO (perfil)\na 2-3 metros de distancia\ncuerpo completo visible",
                           fill=TEXT_SEC, font=("Consolas", 11), justify="center")


PREGUNTAS_DIAGNOSTICO = [
    {
        "id": "tiempo_sintomas",
        "texto": "Hace cuanto tiempo noto algo raro en el animal?",
        "tipo": "opciones",
        "opciones": [
            "Hoy mismo (menos de 24 horas)",
            "1 a 3 dias",
            "4 a 7 dias",
            "Mas de una semana",
            "No he notado nada raro"
        ]
    },
    {
        "id": "apetito",
        "texto": "El animal esta comiendo y bebiendo con normalidad?",
        "tipo": "opciones",
        "opciones": [
            "Si, come y bebe normal",
            "Come menos de lo normal",
            "No ha comido nada hoy",
            "Esta bebiendo mucho mas de lo normal",
            "No se / No lo he notado"
        ]
    },
    {
        "id": "temperatura",
        "texto": "Ha medido la temperatura del animal?",
        "tipo": "opciones",
        "opciones": [
            "No la he medido",
            "Temperatura normal (38-39.5 C)",
            "Temperatura alta (mas de 39.5 C)",
            "Temperatura baja (menos de 38 C)"
        ]
    },
    {
        "id": "movilidad",
        "texto": "Como esta la movilidad del animal?",
        "tipo": "opciones",
        "opciones": [
            "Camina normal, sin problemas",
            "Cojea de una pata",
            "Le cuesta levantarse",
            "Esta echado y no quiere pararse",
            "No he observado su movilidad"
        ]
    },
    {
        "id": "heces_orina",
        "texto": "Ha notado algo raro en las heces u orina?",
        "tipo": "opciones",
        "opciones": [
            "Todo normal",
            "Heces muy liquidas (diarrea)",
            "Heces con sangre",
            "Orina de color oscuro o con sangre",
            "No ha orinado ni defecado",
            "No lo he observado"
        ]
    },
    {
        "id": "otros_animales",
        "texto": "Otros animales del lote tambien muestran sintomas?",
        "tipo": "opciones",
        "opciones": [
            "No, solo este animal",
            "Si, 1 o 2 animales mas",
            "Si, varios animales del lote",
            "No lo he verificado"
        ]
    },
    {
        "id": "vacunas",
        "texto": "El animal tiene vacunas al dia?",
        "tipo": "opciones",
        "opciones": [
            "Si, vacunas al dia (aftosa, brucela, etc.)",
            "Vacunas vencidas o incompletas",
            "No esta vacunado",
            "No se el estado de vacunacion"
        ]
    },
    {
        "id": "info_adicional",
        "texto": "Desea agregar algun dato adicional que considere importante?",
        "tipo": "texto_libre",
        "placeholder": "Ej: el animal estuvo en zona inundada, pario hace 3 dias, cambio de potrero..."
    }
]


class VentanaPreguntas(tk.Toplevel):
    def __init__(self, parent, ruta_imagen, resultado_foto, callback_refinado):
        super().__init__(parent)
        self.parent_app = parent
        self.ruta_imagen = ruta_imagen
        self.resultado_foto = resultado_foto
        self.callback_refinado = callback_refinado
        self.vars_opciones = {}
        self.txt_libre = None
        self.title("FalconVet — Informacion complementaria del ganadero")
        self.configure(bg=BG_DARK)
        self.resizable(False, False)
        self.grab_set()
        self.focus_set()
        self._build_ui()
        self._centrar()

    def _build_ui(self):
        header = tk.Frame(self, bg=BG_PANEL)
        header.pack(fill="x")
        tk.Label(header, text="FalconVet",
                 font=("Georgia", 13, "bold"), bg=BG_PANEL, fg=ACCENT
                 ).pack(side="left", padx=16, pady=10)
        tk.Label(header, text="PREGUNTAS PARA UN DIAGNOSTICO MAS PRECISO",
                 font=("Consolas", 8, "bold"), bg=BG_PANEL, fg=TEXT_SEC
                 ).pack(side="left")
        tk.Frame(self, bg=ACCENT, height=2).pack(fill="x")
        aviso = tk.Frame(self, bg="#1a2035", pady=8)
        aviso.pack(fill="x")
        tk.Label(aviso,
                 text="Responda solo lo que sabe con seguridad. Puede dejar en blanco lo que no aplique.",
                 font=("Consolas", 9, "bold"), bg="#1a2035", fg=ACCENT2,
                 wraplength=680, justify="left"
                 ).pack(anchor="w", padx=16, pady=(0, 2))
        tk.Label(aviso,
                 text="La foto detecta lo VISUAL. Estas preguntas agregan lo que usted sabe del animal que la imagen no puede mostrar.",
                 font=("Consolas", 8), bg="#1a2035", fg=TEXT_SEC,
                 wraplength=680, justify="left"
                 ).pack(anchor="w", padx=16)
        outer = tk.Frame(self, bg=BG_DARK)
        outer.pack(fill="both", expand=True, padx=16, pady=10)
        self._canvas_scroll = tk.Canvas(outer, bg=BG_DARK, highlightthickness=0, width=700, height=420)
        scrollbar = tk.Scrollbar(outer, orient="vertical", command=self._canvas_scroll.yview)
        self.preguntas_frame = tk.Frame(self._canvas_scroll, bg=BG_DARK)
        self.preguntas_frame.bind(
            "<Configure>",
            lambda e: self._canvas_scroll.configure(scrollregion=self._canvas_scroll.bbox("all"))
        )
        self._canvas_scroll.create_window((0, 0), window=self.preguntas_frame, anchor="nw")
        self._canvas_scroll.configure(yscrollcommand=scrollbar.set)
        self._canvas_scroll.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        self._canvas_scroll.bind_all(
            "<MouseWheel>",
            lambda e: self._canvas_scroll.yview_scroll(int(-1 * (e.delta / 120)), "units")
        )
        self._renderizar_preguntas()
        tk.Frame(self, bg="#2a3040", height=1).pack(fill="x")
        btn_bar = tk.Frame(self, bg=BG_PANEL, pady=10)
        btn_bar.pack(fill="x")
        tk.Button(btn_bar, text="Cancelar",
                  command=self.destroy,
                  font=("Consolas", 9), bg=BG_CARD, fg=TEXT_SEC,
                  activebackground=BG_DARK, bd=0, relief="flat",
                  padx=12, pady=6, cursor="hand2"
                  ).pack(side="right", padx=(0, 8))
        tk.Button(btn_bar, text="Generar diagnostico complementario",
                  command=self._enviar,
                  font=("Consolas", 10, "bold"),
                  bg=ACCENT2, fg="white",
                  activebackground="#3a7ab5", bd=0, relief="flat",
                  padx=18, pady=8, cursor="hand2"
                  ).pack(side="right", padx=(0, 6))

    def _renderizar_preguntas(self):
        for i, pregunta in enumerate(PREGUNTAS_DIAGNOSTICO):
            card = tk.Frame(self.preguntas_frame, bg=BG_CARD, padx=14, pady=10)
            card.pack(fill="x", pady=4, padx=4)
            num_row = tk.Frame(card, bg=BG_CARD)
            num_row.pack(fill="x", anchor="w")
            tk.Label(num_row,
                     text=f"  {i + 1}/{len(PREGUNTAS_DIAGNOSTICO)}  ",
                     font=("Consolas", 7, "bold"),
                     bg=ACCENT2, fg="white", padx=4
                     ).pack(side="left")
            tk.Label(num_row,
                     text=f"  {pregunta['texto']}",
                     font=("Consolas", 10, "bold"),
                     bg=BG_CARD, fg=TEXT_PRI,
                     wraplength=600, justify="left"
                     ).pack(side="left", padx=(6, 0))
            if pregunta["tipo"] == "opciones":
                var = tk.StringVar(value="")
                self.vars_opciones[pregunta["id"]] = var
                opts_frame = tk.Frame(card, bg=BG_CARD)
                opts_frame.pack(fill="x", pady=(6, 0))
                for opcion in pregunta["opciones"]:
                    tk.Radiobutton(
                        opts_frame,
                        text=f"  {opcion}",
                        variable=var,
                        value=opcion,
                        font=("Consolas", 9),
                        bg=BG_CARD, fg=TEXT_SEC,
                        selectcolor=BG_PANEL,
                        activebackground=BG_CARD,
                        activeforeground=ACCENT,
                        anchor="w", cursor="hand2"
                    ).pack(fill="x", pady=1)
            elif pregunta["tipo"] == "texto_libre":
                tk.Label(card,
                         text=f"  {pregunta.get('placeholder', '')}",
                         font=("Consolas", 8, "italic"),
                         bg=BG_CARD, fg=TEXT_SEC
                         ).pack(anchor="w", pady=(4, 2))
                self.txt_libre = tk.Text(
                    card, height=3, font=("Consolas", 10),
                    bg=BG_PANEL, fg=TEXT_PRI,
                    insertbackground=ACCENT,
                    bd=1, relief="flat", padx=8, pady=6,
                    highlightthickness=1,
                    highlightcolor=ACCENT2,
                    highlightbackground="#2a3040"
                )
                self.txt_libre.pack(fill="x", pady=(2, 0))

    def _enviar(self):
        respuestas_finales = {}
        for pregunta in PREGUNTAS_DIAGNOSTICO:
            pid = pregunta["id"]
            if pregunta["tipo"] == "opciones":
                val = self.vars_opciones.get(pid, tk.StringVar()).get()
                if val:
                    respuestas_finales[pregunta["texto"]] = val
            elif pregunta["tipo"] == "texto_libre" and self.txt_libre:
                val = self.txt_libre.get("1.0", "end").strip()
                if val:
                    respuestas_finales[pregunta["texto"]] = val
        self.destroy()
        if respuestas_finales:
            self.callback_refinado(self.ruta_imagen, self.resultado_foto, respuestas_finales)

    def _centrar(self):
        self.update_idletasks()
        px = self.parent_app.winfo_x() + (self.parent_app.winfo_width() - self.winfo_width()) // 2
        py = self.parent_app.winfo_y() + (self.parent_app.winfo_height() - self.winfo_height()) // 2
        self.geometry(f"+{max(px, 0)}+{max(py, 0)}")


class BannerDecision(tk.Frame):
    def __init__(self, parent, estado, callback_acuerdo, callback_preguntas, **kwargs):
        super().__init__(parent, bg=BG_PANEL, **kwargs)
        self._build(estado, callback_acuerdo, callback_preguntas)

    def _build(self, estado, callback_acuerdo, callback_preguntas):
        color_estado = {"NORMAL": OK_COLOR, "PRECAUCION": WARN_COLOR, "URGENTE": DANGER_COLOR}.get(estado, ACCENT)
        tk.Frame(self, bg=color_estado, height=3).pack(fill="x")
        contenido = tk.Frame(self, bg="#1C2538", pady=10)
        contenido.pack(fill="x", padx=0)
        tk.Label(contenido,
                 text="Esta de acuerdo con este diagnostico?",
                 font=("Consolas", 10, "bold"),
                 bg="#1C2538", fg=TEXT_PRI
                 ).pack(anchor="w", padx=14, pady=(0, 4))
        tk.Label(contenido,
                 text="Si desea, podemos hacerle unas preguntas rapidas sobre el animal para que el diagnostico sea mas preciso.",
                 font=("Consolas", 9),
                 bg="#1C2538", fg=TEXT_SEC,
                 wraplength=480, justify="left"
                 ).pack(anchor="w", padx=14, pady=(0, 8))
        botones = tk.Frame(contenido, bg="#1C2538")
        botones.pack(anchor="w", padx=14)
        tk.Button(botones,
                  text="Si, estoy de acuerdo",
                  command=callback_acuerdo,
                  font=("Consolas", 9, "bold"),
                  bg=OK_COLOR, fg="white",
                  activebackground="#3a9a5c",
                  bd=0, relief="flat", padx=14, pady=7,
                  cursor="hand2"
                  ).pack(side="left", padx=(0, 8))
        tk.Button(botones,
                  text="Mejorar diagnostico\ncon preguntas",
                  command=callback_preguntas,
                  font=("Consolas", 9, "bold"),
                  bg=ACCENT2, fg="white",
                  activebackground="#3a7ab5",
                  bd=0, relief="flat", padx=14, pady=7,
                  justify="center",
                  cursor="hand2"
                  ).pack(side="left")
        tk.Frame(self, bg=color_estado, height=2).pack(fill="x")


class VentanaInstrucciones(tk.Toplevel):
    INSTRUCCIONES = [
        ("D", "Distancia",       "Parate a 2-3 metros del animal.\nQue el cuerpo completo quepa en la foto."),
        ("L", "Luz natural",     "Toma la foto de dia, con buena luz.\nEvita sol de frente o sombras muy oscuras."),
        ("A", "Angulo lateral",  "Fotografía al animal de LADO (perfil).\nAsi se ve postura y cuerpo completo."),
        ("P", "Partes clave",    "Si hay algo raro (cojera, herida, ojo),\ntoma una foto extra de ese punto."),
        ("M", "Sin movimiento",  "Espera a que el animal este quieto.\nEvita fotos borrosas o movidas."),
        ("U", "Un animal",       "Que aparezca solo la vaca a analizar.\nEvita que otros animales la tapen."),
    ]

    def __init__(self, parent, callback_ok):
        super().__init__(parent)
        self.callback_ok = callback_ok
        self.title("FalconVet — Como tomar la foto correctamente")
        self.configure(bg=BG_DARK)
        self.resizable(False, False)
        self.grab_set()
        self.focus_set()
        header = tk.Frame(self, bg=BG_PANEL, pady=0)
        header.pack(fill="x")
        tk.Label(header, text="FalconVet", font=("Georgia", 14, "bold"),
                 bg=BG_PANEL, fg=ACCENT).pack(side="left", padx=16, pady=10)
        tk.Label(header, text="PROTOCOLO DE CAPTURA FOTOGRAFICA",
                 font=("Consolas", 8, "bold"), bg=BG_PANEL, fg=TEXT_SEC).pack(side="left")
        tk.Label(header, text="v1.0", font=("Consolas", 8),
                 bg=BG_PANEL, fg=TEXT_SEC).pack(side="right", padx=16)
        tk.Frame(self, bg=ACCENT, height=2).pack(fill="x")
        body = tk.Frame(self, bg=BG_DARK)
        body.pack(fill="both", expand=True, padx=14, pady=12)
        left_panel = tk.Frame(body, bg=BG_CARD, bd=0)
        left_panel.pack(side="left", fill="both", expand=True, padx=(0, 10))
        tk.Label(left_panel, text="IMAGEN DE REFERENCIA",
                 font=("Consolas", 8, "bold"), bg=BG_CARD, fg=ACCENT).pack(
                 anchor="w", padx=10, pady=(8, 4))
        IMG_W, IMG_H = 480, 320
        ref_canvas = tk.Canvas(left_panel, width=IMG_W, height=IMG_H,
                               bg="#0D1520", highlightthickness=1,
                               highlightbackground=ACCENT)
        ref_canvas.pack(padx=10, pady=(0, 6))
        self.after(50, lambda: cargar_imagen_referencia(ref_canvas, IMG_W, IMG_H))
        right_panel = tk.Frame(body, bg=BG_DARK, width=260)
        right_panel.pack(side="right", fill="y")
        right_panel.pack_propagate(False)
        tk.Label(right_panel, text="PASOS A SEGUIR",
                 font=("Consolas", 8, "bold"), bg=BG_DARK, fg=ACCENT).pack(
                 anchor="w", pady=(2, 6))
        for icono, titulo, desc in self.INSTRUCCIONES:
            card = tk.Frame(right_panel, bg=BG_CARD, padx=10, pady=6)
            card.pack(fill="x", pady=3)
            top_row = tk.Frame(card, bg=BG_CARD)
            top_row.pack(anchor="w", fill="x")
            tk.Label(top_row, text=icono, font=("Consolas", 14, "bold"),
                     bg=BG_CARD, fg=ACCENT).pack(side="left", padx=(0, 6))
            tk.Label(top_row, text=titulo, font=("Consolas", 9, "bold"),
                     bg=BG_CARD, fg=TEXT_PRI).pack(side="left")
            tk.Label(card, text=desc, font=("Consolas", 8),
                     bg=BG_CARD, fg=TEXT_SEC, justify="left",
                     wraplength=220).pack(anchor="w", pady=(2, 0))
        tk.Frame(self, bg="#2a3040", height=1).pack(fill="x", pady=(4, 0))
        btn_bar = tk.Frame(self, bg=BG_PANEL, pady=10)
        btn_bar.pack(fill="x")
        tk.Label(btn_bar,
                 text="La calidad de la foto determina la precision del diagnostico.",
                 font=("Consolas", 8), bg=BG_PANEL, fg=WARN_COLOR).pack(side="left", padx=16)
        tk.Button(btn_bar, text="Cancelar",
                  command=self.destroy,
                  font=("Consolas", 9), bg=BG_CARD, fg=TEXT_SEC,
                  activebackground=BG_DARK, activeforeground=TEXT_PRI,
                  bd=0, relief="flat", padx=12, pady=6, cursor="hand2"
                  ).pack(side="right", padx=(0, 8))
        tk.Button(btn_bar, text="Entendido — Cargar foto",
                  command=self._ok,
                  font=("Consolas", 10, "bold"),
                  bg=ACCENT2, fg="white",
                  activebackground="#3a7ab5", activeforeground="white",
                  bd=0, relief="flat", padx=18, pady=8, cursor="hand2"
                  ).pack(side="right", padx=(0, 6))
        self.update_idletasks()
        px = parent.winfo_x() + (parent.winfo_width()  - self.winfo_width())  // 2
        py = parent.winfo_y() + (parent.winfo_height() - self.winfo_height()) // 2
        self.geometry(f"+{max(px,0)}+{max(py,0)}")

    def _ok(self):
        self.destroy()
        self.callback_ok()


class FalconVetApp:
    def __init__(self, root):
        self.root = root
        self.root.title("FalconVet")
        self.root.geometry("1000x700")
        self.root.configure(bg=BG_DARK)
        self.historial = cargar_historial()
        self.ruta_imagen = None
        self.photo_tk = None
        self._ultimo_resultado_foto = None
        self._ultimo_estado_foto = "NORMAL"
        self._banner_decision = None
        self._analizando = False
        self._progreso_job = None
        self._build_ui()

    def _build_ui(self):
        topbar = tk.Frame(self.root, bg=BG_PANEL, height=56)
        topbar.pack(fill="x", side="top")
        topbar.pack_propagate(False)
        tk.Label(topbar, text="FalconVet", font=("Georgia", 18, "bold"), bg=BG_PANEL, fg=ACCENT).pack(side="left", padx=(20,6), pady=8)
        tk.Label(topbar, text="Diagnostico Bovino IA", font=("Consolas", 10), bg=BG_PANEL, fg=TEXT_SEC).pack(side="left", padx=(10,0))
        self.estado_label = tk.Label(topbar, text="Sistema Listo", font=("Consolas", 10), bg=BG_PANEL, fg=OK_COLOR)
        self.estado_label.pack(side="right", padx=20)
        self.progreso_frame = tk.Frame(self.root, bg=BG_DARK, height=8)
        self.progreso_frame.pack(fill="x", side="top")
        self.progreso_canvas = tk.Canvas(self.progreso_frame, height=8, bg=BG_CARD, highlightthickness=0)
        self.progreso_canvas.pack(fill="x")
        self.progreso_texto = tk.Label(self.root, text="", font=("Consolas", 8), bg=BG_DARK, fg=ACCENT)
        self.progreso_texto.pack(anchor="e", padx=20)
        main = tk.Frame(self.root, bg=BG_DARK)
        main.pack(fill="both", expand=True, padx=16, pady=12)
        left = tk.Frame(main, bg=BG_PANEL, width=420)
        left.pack(side="left", fill="both", expand=True, padx=(0,8))
        left.pack_propagate(False)
        tk.Label(left, text="IMAGEN DE LA VACA", font=("Consolas", 9, "bold"), bg=BG_PANEL, fg=TEXT_SEC).pack(anchor="w", padx=16, pady=(14,6))
        self.img_frame = tk.Frame(left, bg=BG_CARD, height=280)
        self.img_frame.pack(fill="x", padx=16)
        self.img_frame.pack_propagate(False)
        self.img_label = tk.Label(self.img_frame,
            text="Ninguna imagen cargada\nHaz clic en 'Cargar foto'",
            font=("Consolas", 11), bg=BG_CARD, fg=TEXT_SEC, justify="center", cursor="hand2")
        self.img_label.pack(expand=True)
        self.img_label.bind("<Button-1>", lambda e: self.mostrar_guia_foto())
        btn_frame = tk.Frame(left, bg=BG_PANEL)
        btn_frame.pack(fill="x", padx=16, pady=12)
        tk.Button(btn_frame, text="Cargar foto",
                  command=self.mostrar_guia_foto,
                  font=("Consolas", 10, "bold"), bg="#2A2F42", fg=ACCENT,
                  activebackground="#1C2030", activeforeground=ACCENT,
                  bd=3, relief="raised", padx=12, pady=8, cursor="hand2"
                  ).pack(side="left", fill="x", expand=True, padx=(0,6))
        tk.Button(btn_frame, text="Analizar Salud",
                  command=self.iniciar_analisis,
                  font=("Consolas", 10, "bold"), bg="#2A2F42", fg=ACCENT2,
                  activebackground="#1C2030", activeforeground=ACCENT2,
                  bd=3, relief="raised", padx=12, pady=8, cursor="hand2"
                  ).pack(side="left", fill="x", expand=True)
        self.info_label = tk.Label(left, text="", font=("Consolas", 9), bg=BG_PANEL, fg=TEXT_SEC)
        self.info_label.pack(anchor="w", padx=16)
        tk.Label(left, text="HISTORIAL DE ANALISIS", font=("Consolas", 9, "bold"), bg=BG_PANEL, fg=TEXT_SEC).pack(anchor="w", padx=16, pady=(18,6))
        hist_frame = tk.Frame(left, bg=BG_CARD)
        hist_frame.pack(fill="both", expand=True, padx=16, pady=(0,16))
        self.hist_list = tk.Listbox(hist_frame, bg=BG_CARD, fg=TEXT_SEC, font=("Consolas", 9),
            bd=0, relief="flat", selectbackground=BG_PANEL, selectforeground=ACCENT,
            activestyle="none", highlightthickness=0)
        self.hist_list.pack(fill="both", expand=True, padx=6, pady=6)
        self.hist_list.bind("<<ListboxSelect>>", self.ver_historial)
        self._refrescar_historial()
        right = tk.Frame(main, bg=BG_PANEL, width=540)
        right.pack(side="right", fill="both", expand=True)
        right.pack_propagate(False)
        tk.Label(right, text="DIAGNOSTICO IA", font=("Consolas", 9, "bold"), bg=BG_PANEL, fg=TEXT_SEC).pack(anchor="w", padx=16, pady=(14,6))
        badge_row = tk.Frame(right, bg=BG_PANEL)
        badge_row.pack(anchor="w", padx=16, pady=(0,8))
        self.badge_label = tk.Label(badge_row, text="  SIN ANALISIS  ",
            font=("Consolas", 10, "bold"), bg=BG_CARD, fg=TEXT_SEC, padx=8, pady=4)
        self.badge_label.pack(side="left")
        self.banner_frame = tk.Frame(right, bg=BG_PANEL)
        self.banner_frame.pack(fill="x", padx=16, pady=(0, 6))
        result_frame = tk.Frame(right, bg=BG_CARD)
        result_frame.pack(fill="both", expand=True, padx=16, pady=(0,12))
        scrollbar = tk.Scrollbar(result_frame)
        scrollbar.pack(side="right", fill="y")
        self.result_text = tk.Text(result_frame, bg=BG_CARD, fg=TEXT_PRI, font=("Consolas", 11),
            wrap="word", bd=0, relief="flat", padx=14, pady=14,
            yscrollcommand=scrollbar.set, state="disabled", cursor="arrow",
            spacing1=4, spacing3=4)
        self.result_text.pack(fill="both", expand=True)
        scrollbar.config(command=self.result_text.yview)
        self._set_result("Carga una foto de tu vaca y presiona\n'Analizar Salud' para comenzar.\n\nFalconVet identificara patrones visuales\nde salud o enfermedad en el animal.")

    def mostrar_guia_foto(self):
        VentanaInstrucciones(self.root, callback_ok=self.cargar_foto)

    def _animar_progreso(self, pos=0):
        """Barra indeterminada tipo 'serpiente' que nunca se congela."""
        if not self._analizando:
            return
        ancho = self.progreso_canvas.winfo_width()
        if ancho < 10:
            ancho = 1000
        self.progreso_canvas.delete("all")
        # Fondo
        self.progreso_canvas.create_rectangle(0, 0, ancho, 8, fill=BG_CARD, outline="")
        # Segmento animado de 200px que rebota
        seg = 200
        ciclo = (ancho + seg) * 2
        p = pos % ciclo
        if p <= ancho + seg:
            x1 = p - seg
            x2 = p
        else:
            x1 = ciclo - p
            x2 = x1 + seg
        x1 = max(0, x1)
        x2 = min(ancho, x2)
        self.progreso_canvas.create_rectangle(x1, 0, x2, 8, fill="#4B8EC8", outline="")
        self.progreso_texto.configure(text="Analizando...", fg="#4B8EC8")
        self._progreso_job = self.root.after(30, lambda: self._animar_progreso(pos + 12))

    def _detener_progreso(self):
        self._analizando = False
        if hasattr(self, '_progreso_job') and self._progreso_job:
            self.root.after_cancel(self._progreso_job)
            self._progreso_job = None

    def cargar_foto(self):
        ruta = filedialog.askopenfilename(
            title="Selecciona foto de la vaca",
            filetypes=[("Imagenes", "*.jpg *.jpeg *.png *.webp"), ("Todos", "*.*")])
        if not ruta:
            return
        self.ruta_imagen = ruta
        try:
            img = Image.open(ruta)
            img.thumbnail((400, 260), Image.LANCZOS)
            self.photo_tk = ImageTk.PhotoImage(img)
            self.img_label.configure(image=self.photo_tk, text="")
            self.info_label.configure(
                text=f"Archivo: {os.path.basename(ruta)}  |  {os.path.getsize(ruta)//1024} KB")
            self.estado_label.configure(text="Imagen cargada", fg=ACCENT)
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo cargar la imagen:\n{e}")

    def iniciar_analisis(self):
        if not self.ruta_imagen:
            messagebox.showwarning("Atencion", "Primero carga una foto de la vaca.")
            return
        self._limpiar_banner()
        self._analizando = True
        self.estado_label.configure(text="Analizando...", fg=WARN_COLOR)
        self.badge_label.configure(text="  ANALIZANDO...  ", bg=BG_CARD, fg=WARN_COLOR)
        self._set_result("La IA esta analizando la imagen...\n\nEsto puede tomar unos segundos.")
        self._animar_progreso(0)
        analizar_imagen(self.ruta_imagen, self._on_resultado)

    def _on_resultado(self, texto, error):
        self.root.after(0, lambda: self._mostrar_resultado(texto, error))

    def _mostrar_resultado(self, texto, error):
        self._detener_progreso()
        ancho = self.progreso_canvas.winfo_width()
        self.progreso_canvas.delete("all")
        self.progreso_canvas.create_rectangle(0, 0, ancho, 8, fill=OK_COLOR, outline="")
        self.progreso_texto.configure(text="Analisis completado — 100%", fg=OK_COLOR)
        self.root.after(1500, lambda: [self.progreso_canvas.delete("all"),
                                        self.progreso_texto.configure(text="")])
        if error:
            self.estado_label.configure(text="Error", fg=DANGER_COLOR)
            self.badge_label.configure(text="  ERROR  ", bg=DANGER_COLOR, fg="white")
            self._set_result(f"Error:\n\n{error}")
            return
        ultima_linea = texto.strip().split("\n")[-1].upper()
        if "URGENTE" in ultima_linea:
            estado, color = "URGENTE", DANGER_COLOR
        elif "PRECAUCION" in ultima_linea or "PRECAUCIÓN" in ultima_linea:
            estado, color = "PRECAUCION", WARN_COLOR
        else:
            estado, color = "NORMAL", OK_COLOR
        self.estado_label.configure(text=f"{estado}", fg=color)
        self.badge_label.configure(text=f"  {estado}  ", bg=color, fg="white")
        self._set_result(texto)
        self._ultimo_resultado_foto = texto
        self._ultimo_estado_foto = estado
        self.root.after(800, lambda: self._mostrar_banner_decision(estado))
        entrada = {
            "fecha": datetime.now().strftime("%d/%m/%Y %H:%M"),
            "imagen": os.path.basename(self.ruta_imagen),
            "ruta": self.ruta_imagen,
            "estado": estado,
            "resultado": texto
        }
        self.historial.insert(0, entrada)
        self.historial = self.historial[:50]
        guardar_historial(self.historial)
        self._refrescar_historial()

    def _limpiar_banner(self):
        if self._banner_decision:
            self._banner_decision.destroy()
            self._banner_decision = None

    def _mostrar_banner_decision(self, estado):
        self._limpiar_banner()
        self._banner_decision = BannerDecision(
            self.banner_frame,
            estado=estado,
            callback_acuerdo=self._on_acuerdo,
            callback_preguntas=self._abrir_preguntas
        )
        self._banner_decision.pack(fill="x")

    def _on_acuerdo(self):
        self._limpiar_banner()
        confirmacion = tk.Frame(self.banner_frame, bg="#1a3020", pady=6)
        confirmacion.pack(fill="x")
        tk.Label(confirmacion,
                 text="Diagnostico confirmado. Siga las recomendaciones indicadas.",
                 font=("Consolas", 9), bg="#1a3020", fg=OK_COLOR
                 ).pack(anchor="w", padx=14)
        self.root.after(4000, confirmacion.destroy)

    def _abrir_preguntas(self):
        self._limpiar_banner()
        if not self._ultimo_resultado_foto:
            return
        VentanaPreguntas(
            parent=self.root,
            ruta_imagen=self.ruta_imagen,
            resultado_foto=self._ultimo_resultado_foto,
            callback_refinado=self._iniciar_analisis_complementario
        )

    def _iniciar_analisis_complementario(self, ruta_imagen, resultado_foto, respuestas):
        self._analizando = True
        self.estado_label.configure(text="Refinando diagnostico...", fg=WARN_COLOR)
        self.badge_label.configure(text="  REFINANDO...  ", bg=BG_CARD, fg=WARN_COLOR)
        self._set_result(
            "Combinando analisis fotografico con\n"
            "la informacion que usted proporciono...\n\n"
            "Generando diagnostico complementario."
        )
        self._animar_progreso(0)
        analizar_con_preguntas(
            ruta_imagen, resultado_foto, respuestas,
            self._on_resultado_complementario
        )

    def _on_resultado_complementario(self, texto, error):
        self.root.after(0, lambda: self._mostrar_resultado_complementario(texto, error))

    def _mostrar_resultado_complementario(self, texto, error):
        self._detener_progreso()
        ancho = self.progreso_canvas.winfo_width()
        self.progreso_canvas.delete("all")
        self.progreso_canvas.create_rectangle(0, 0, ancho, 8, fill=ACCENT, outline="")
        self.progreso_texto.configure(text="Diagnostico complementario completado", fg=ACCENT)
        self.root.after(2000, lambda: [self.progreso_canvas.delete("all"),
                                        self.progreso_texto.configure(text="")])
        if error:
            self.estado_label.configure(text="Error", fg=DANGER_COLOR)
            self._set_result(f"Error en analisis complementario:\n\n{error}")
            return
        ultima_linea = texto.strip().split("\n")[-1].upper()
        if "URGENTE" in ultima_linea:
            estado, color = "URGENTE", DANGER_COLOR
        elif "PRECAUCION" in ultima_linea or "PRECAUCIÓN" in ultima_linea:
            estado, color = "PRECAUCION", WARN_COLOR
        else:
            estado, color = "NORMAL", OK_COLOR
        self.estado_label.configure(text=f"{estado} (con datos del ganadero)", fg=color)
        self.badge_label.configure(text=f"  {estado} + DATOS  ", bg=color, fg="white")
        self._set_result(texto)
        entrada = {
            "fecha": datetime.now().strftime("%d/%m/%Y %H:%M"),
            "imagen": os.path.basename(self.ruta_imagen) + " [complementado]",
            "ruta": self.ruta_imagen,
            "estado": estado,
            "resultado": texto
        }
        self.historial.insert(0, entrada)
        self.historial = self.historial[:50]
        guardar_historial(self.historial)
        self._refrescar_historial()

    def _set_result(self, texto):
        self.result_text.configure(state="normal")
        self.result_text.delete("1.0", "end")
        self.result_text.tag_configure("titulo",         foreground=ACCENT,       font=("Consolas", 11, "bold"))
        self.result_text.tag_configure("urgente",        foreground=DANGER_COLOR, font=("Consolas", 11, "bold"))
        self.result_text.tag_configure("normal",         foreground=OK_COLOR,     font=("Consolas", 11, "bold"))
        self.result_text.tag_configure("precaucion",     foreground=WARN_COLOR,   font=("Consolas", 11, "bold"))
        self.result_text.tag_configure("texto",          foreground=TEXT_PRI,     font=("Consolas", 10))
        self.result_text.tag_configure("complementario", foreground=ACCENT,       font=("Consolas", 11, "bold"))
        for linea in texto.split("\n"):
            upper = linea.upper()
            if "DIAGNOSTICO COMPLEMENTARIO" in upper:
                self.result_text.insert("end", linea + "\n", "complementario")
            elif any(x in upper for x in ["CONDICION","POSTURA","CABEZA","PELAJE","VIENTRE",
                                           "ACTITUD","DIAGNOSTICO","RECOMENDACIONES",
                                           "SENALES CLINICAS","URGENCIA","ACCIONES INMEDIATAS"]):
                self.result_text.insert("end", linea + "\n", "titulo")
            elif "URGENTE" in upper:
                self.result_text.insert("end", linea + "\n", "urgente")
            elif "PRECAUCION" in upper or "PRECAUCIÓN" in upper:
                self.result_text.insert("end", linea + "\n", "precaucion")
            elif "NORMAL" in upper:
                self.result_text.insert("end", linea + "\n", "normal")
            else:
                self.result_text.insert("end", linea + "\n", "texto")
        self.result_text.configure(state="disabled")

    def _refrescar_historial(self):
        self.hist_list.delete(0, "end")
        for h in self.historial:
            icono = {"NORMAL": "OK", "PRECAUCION": "!!", "URGENTE": "XX"}.get(h.get("estado", ""), "?")
            self.hist_list.insert("end", f"{icono} {h['fecha']}  {h['imagen'][:20]}")

    def ver_historial(self, event):
        sel = self.hist_list.curselection()
        if not sel:
            return
        h = self.historial[sel[0]]
        self._set_result(h["resultado"])
        estado = h.get("estado", "NORMAL")
        color = {"NORMAL": OK_COLOR, "PRECAUCION": WARN_COLOR, "URGENTE": DANGER_COLOR}.get(estado, TEXT_SEC)
        self.badge_label.configure(text=f"  {estado}  ", bg=color, fg="white")
        ruta = h.get("ruta", "")
        if ruta and os.path.exists(ruta):
            try:
                img = Image.open(ruta)
                img.thumbnail((400, 260), Image.LANCZOS)
                self.photo_tk = ImageTk.PhotoImage(img)
                self.img_label.configure(image=self.photo_tk, text="")
                self.info_label.configure(text=f"Archivo: {h['imagen']}")
            except:
                pass


if __name__ == "__main__":
    root = tk.Tk()
    app = FalconVetApp(root)
    root.mainloop()
