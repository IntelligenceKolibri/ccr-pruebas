"""Acceso a datos de la app de residentes.
- Residentes y avisos: Sheet de la Intranet (correo, nombre, casa, estatus de pago).
- Pases y Paquetes: pestañas de la Bitácora Vehicular (las mismas que lee la caseta).
Sin Secrets funciona en modo prueba con CSV locales."""
import json
import os
import re

import pandas as pd

TABS = {
    "Paquetes": ["ID", "Casa", "Residente", "Paqueteria", "A nombre de", "Esperado", "Nota", "Estado",
                 "Foto", "Llego", "Entregado", "Registró"],
    "Pases": ["Codigo", "Casa", "Autoriza", "Visita", "Placas", "Vehiculo", "Tipo", "Vigencia", "Estado", "Creado"],
}


def solo_digitos(s):
    return re.sub(r"\D", "", str(s))[-10:]


class Local:
    nombre = "local"

    def __init__(self, folder="data"):
        self.f = folder
        os.makedirs(folder, exist_ok=True)

    def _p(self, t):
        return os.path.join(self.f, t.replace(" ", "_") + ".csv")

    def residentes(self):
        p = self._p("residentes")
        if not os.path.exists(p):
            pd.DataFrame([["5512345678", "Ana García López", "Calz 14", "Pagado", "Vecino"],
                          ["5587654321", "Luis Pérez", "Cda 19 int 102", "Moroso", "Vecino"],
                          ["ana@gmail.com", "Ana Correo", "Calz 14", "Pagado", "Vecino"],
                          ["", "", "", "", ""]],
                         columns=["Email", "Nombre", "Casa", "Estatus", "Rol"]).to_csv(p, index=False)
        return pd.read_csv(p, dtype=str, keep_default_na=False)

    def avisos(self):
        return ["Vecinos, les recordamos que es muy importante que *cada habitante* se haga *responsable* de sus visitantes. 🚗\n\nSeamos *responsables* y fomentemos una sana convivencia. 🤝🏡"]

    def alerta(self, row):
        self.append_raw("Alertas", row)

    def append_raw(self, t, row):
        p = self._p(t)
        df = pd.read_csv(p, dtype=str) if os.path.exists(p) else pd.DataFrame()
        pd.concat([df, pd.DataFrame([row])]).to_csv(p, index=False)

    def load(self, t):
        p = self._p(t)
        if not os.path.exists(p):
            pd.DataFrame(columns=TABS[t]).to_csv(p, index=False)
        return pd.read_csv(p, dtype=str, keep_default_na=False)

    def append(self, t, row):
        df = self.load(t)
        pd.concat([df, pd.DataFrame([{c: row.get(c, "") for c in df.columns}])]).to_csv(self._p(t), index=False)

    def update(self, t, key_col, key, ch):
        df = self.load(t)
        for c, v in ch.items():
            df.loc[df[key_col] == key, c] = v
        df.to_csv(self._p(t), index=False)


class Sheets:
    nombre = "sheets"

    def __init__(self, secrets):
        import gspread
        self.gs = gspread
        info = json.loads(secrets["gcp_json"]) if "gcp_json" in secrets else dict(secrets["gcp_service_account"])
        self.email = info.get("client_email")
        gc = gspread.service_account_from_dict(info)
        try:
            self.res = gc.open_by_url(secrets["residentes_url"])
        except Exception as e:
            raise RuntimeError(f"No pude abrir el Sheet de residentes. ¿Lo compartiste con {self.email}? ({e})")
        try:
            self.bit = gc.open_by_url(secrets["bitacora_url"])
        except Exception as e:
            raise RuntimeError(f"No pude abrir la Bitácora Vehicular. ¿La compartiste con {self.email}? ({e})")
        self.s = secrets
        self._ws = {}

    def _hoja(self, sh, nombre_o_gid):
        v = str(nombre_o_gid)
        if v.isdigit():
            return sh.get_worksheet_by_id(int(v))
        return sh.worksheet(v)

    def residentes(self):
        w = self._hoja(self.res, self.s.get("residentes_hoja", "Usuarios"))
        vals = w.get_all_values()
        if not vals:
            return pd.DataFrame()
        h = [x.strip() or f"col{i}" for i, x in enumerate(vals[0])]
        return pd.DataFrame([r + [""] * (len(h) - len(r)) for r in vals[1:]], columns=h)

    def avisos(self):
        out = []
        try:
            w = self._hoja(self.res, self.s.get("avisos_hoja", "Anuncios"))
            out += [c.strip() for r in w.get_all_values() for c in r[:1] if c.strip()]
        except Exception:
            pass
        try:
            for r in self.res.worksheet("Comunicados").get_all_records():
                t, m = str(r.get("Título", "")).strip(), str(r.get("Mensaje", "")).strip()
                if t or m:
                    out.insert(0, f"*{t}*\n{m}" if t else m)
        except Exception:
            pass
        return out

    def alerta(self, row):
        """Registra el botón de pánico en la pestaña Alertas (si existe)."""
        w = self.res.worksheet("Alertas")
        h = w.row_values(1)
        w.append_row([row.get(c, "") for c in h], value_input_option="USER_ENTERED")

    def ws(self, t):
        if t not in self._ws:
            try:
                w = self.bit.worksheet(t)
            except self.gs.WorksheetNotFound:
                w = self.bit.add_worksheet(t, rows=500, cols=len(TABS[t]))
                w.update(values=[TABS[t]], range_name="A1")
            self._ws[t] = w
        return self._ws[t]

    def load(self, t):
        vals = self.ws(t).get_all_values()
        h = vals[0] if vals else TABS[t]
        return pd.DataFrame([r + [""] * (len(h) - len(r)) for r in vals[1:]], columns=h)

    def append(self, t, row):
        from gspread.utils import rowcol_to_a1
        w = self.ws(t)
        h = w.row_values(1)
        r = len(w.col_values(1)) + 1
        if r > w.row_count:
            w.add_rows(100)
        w.update(values=[[row.get(c, "") for c in h]], range_name=f"A{r}:{rowcol_to_a1(r, len(h))}",
                 value_input_option="USER_ENTERED")

    def update(self, t, key_col, key, ch):
        w = self.ws(t)
        h = w.row_values(1)
        col = w.col_values(h.index(key_col) + 1)
        if key in col:
            r = col.index(key) + 1
            for c, v in ch.items():
                w.update_cell(r, h.index(c) + 1, v)


def get_datos(secrets):
    if not any(k in secrets for k in ("residentes_url", "bitacora_url", "gcp_json")):
        return Local()
    falta = [k for k in ("residentes_url", "bitacora_url") if k not in secrets]
    if "gcp_json" not in secrets and "gcp_service_account" not in secrets:
        falta.append("gcp_json")
    if falta:
        raise RuntimeError("Faltan en los Secrets: " + ", ".join(falta))
    return Sheets(secrets)


def clave(x):
    """Normaliza lo que escribe el residente: teléfono -> 10 dígitos; correo -> minúsculas."""
    x = str(x or "").strip().lower()
    d = re.sub(r"\D", "", x)
    if "@" not in x and len(d) >= 10 and len(d) >= len(re.sub(r"[\s\-\(\)\+\.]", "", x)) - 0:
        return d[-10:]
    return re.sub(r"\s", "", x)


def normaliza_residentes(df):
    """Hoja Usuarios: Email (teléfono o correo), Nombre, Casa, Estatus, Rol."""
    if df.empty:
        return pd.DataFrame(columns=["id", "nombre", "casa", "estatus", "rol"])
    cols = {c.strip().lower(): c for c in df.columns}
    g = lambda *ns, pos=0: df[next((cols[n] for n in ns if n in cols), df.columns[pos])].astype(str).str.strip()
    out = pd.DataFrame({"id": g("email", "correo", "teléfono", pos=0).map(clave), "nombre": g("nombre", pos=1),
                        "casa": g("casa", pos=2), "estatus": g("estatus", pos=3),
                        "rol": g("rol", pos=4) if len(df.columns) > 4 else "Vecino"})
    return out[(out["id"] != "") & (out["id"] != "nan")]
