"""Interfaz web con Flask para el sistema de maquinaria."""

from __future__ import annotations

from datetime import datetime
import os

from flask import Flask, redirect, render_template_string, request, url_for

import correctivo
import equipos
import preventivo
import reportes
import stock


app = Flask(__name__)


BASE_HTML = """
<!doctype html>
<html lang="es">
<head>
    <meta charset="utf-8">
    <title>{{ titulo }}</title>
    <style>
        body { margin: 0; font-family: Arial, sans-serif; background: #f3f6f8; color: #1f2937; }
        header { background: #1f2937; color: white; padding: 18px 28px; }
        nav { background: #e5e7eb; padding: 12px 24px; display: flex; gap: 10px; flex-wrap: wrap; }
        nav a { color: #111827; text-decoration: none; background: white; padding: 9px 14px; border-radius: 6px; border: 1px solid #d1d5db; }
        main { padding: 24px; }
        .panel { background: white; border: 1px solid #d9dee5; border-radius: 8px; padding: 18px; margin-bottom: 18px; }
        .grid { display: grid; grid-template-columns: repeat(3, minmax(180px, 1fr)); gap: 12px; }
        label { display: block; font-weight: bold; margin-bottom: 4px; }
        input, select, textarea { width: 100%; padding: 8px; box-sizing: border-box; border: 1px solid #cbd5e1; border-radius: 5px; }
        textarea { min-height: 70px; }
        button { background: #2563eb; color: white; border: none; padding: 10px 14px; border-radius: 5px; cursor: pointer; margin-right: 6px; }
        button.sec { background: #4b5563; }
        button.warn { background: #b91c1c; }
        table { width: 100%; border-collapse: collapse; background: white; }
        th, td { border: 1px solid #d9dee5; padding: 8px; text-align: left; }
        th { background: #eef2f7; }
        .ok { background: #dcfce7; border: 1px solid #86efac; padding: 10px; border-radius: 6px; margin-bottom: 12px; }
        .err { background: #fee2e2; border: 1px solid #fca5a5; padding: 10px; border-radius: 6px; margin-bottom: 12px; }
        .cards { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; }
        .card { background: white; border: 1px solid #d9dee5; border-radius: 8px; padding: 14px; }
        .card strong { display: block; font-size: 24px; margin-top: 8px; }
    </style>
</head>
<body>
<header><h1>SISTEMA DE GESTION DE MAQUINARIA</h1></header>
<nav>
    <a href="{{ url_for('inicio') }}">Inicio</a>
    <a href="{{ url_for('vista_equipos') }}">Equipos</a>
    <a href="{{ url_for('vista_preventivo') }}">Preventivo</a>
    <a href="{{ url_for('vista_correctivo') }}">Correctivo</a>
    <a href="{{ url_for('vista_stock') }}">Stock</a>
    <a href="{{ url_for('vista_reportes') }}">Reportes</a>
</nav>
<main>
    {% if mensaje %}<div class="ok">{{ mensaje }}</div>{% endif %}
    {% if error %}<div class="err">{{ error }}</div>{% endif %}
    {{ contenido|safe }}
</main>
</body>
</html>
"""


def pagina(titulo: str, contenido: str, mensaje: str = "", error: str = ""):
    return render_template_string(BASE_HTML, titulo=titulo, contenido=contenido, mensaje=mensaje, error=error)


def fecha_iso(fecha: str) -> str:
    texto = fecha.strip()
    if not texto:
        return ""
    return datetime.strptime(texto, "%d/%m/%Y").strftime("%Y-%m-%d")


def fecha_pantalla(fecha) -> str:
    if not fecha:
        return ""
    try:
        return datetime.strptime(str(fecha), "%Y-%m-%d").strftime("%d/%m/%Y")
    except ValueError:
        return str(fecha)


@app.get("/")
def inicio():
    contenido = """
    <div class="panel">
        <h2>Bienvenido</h2>
        <p>Esta version web usa los mismos modulos Python y los mismos archivos JSON de la carpeta datos.</p>
    </div>
    """
    return pagina("Inicio", contenido)


@app.route("/equipos", methods=["GET", "POST"])
def vista_equipos():
    mensaje = error = ""
    if request.method == "POST":
        accion = request.form.get("accion")
        try:
            if accion == "registrar":
                equipos.registrar_equipo(
                    request.form["codigo"],
                    request.form["nombre"],
                    request.form["modelo"],
                    request.form["horas_uso"],
                    request.form["area_asignada"],
                    request.form["estado"],
                )
                mensaje = "Equipo registrado correctamente."
            elif accion == "actualizar":
                equipos.actualizar_datos_tecnicos(
                    request.form["codigo"],
                    horas_uso=request.form["horas_uso"],
                    modelo=request.form["modelo"],
                    area_asignada=request.form["area_asignada"],
                    estado=request.form["estado"],
                )
                mensaje = "Equipo actualizado correctamente."
        except Exception as exc:
            error = str(exc)
    filas = "".join(
        f"<tr><td>{e.get('codigo','')}</td><td>{e.get('nombre','')}</td><td>{e.get('modelo','')}</td>"
        f"<td>{e.get('area_asignada','')}</td><td>{e.get('horas_uso','')}</td><td>{e.get('estado','')}</td></tr>"
        for e in equipos.listar_equipos()
    )
    contenido = f"""
    <div class="panel"><h2>Gestion de equipos</h2>
    <form method="post" class="grid">
        <div><label>Codigo</label><input name="codigo" required></div>
        <div><label>Nombre</label><input name="nombre" required></div>
        <div><label>Modelo</label><input name="modelo" required></div>
        <div><label>Area asignada</label><input name="area_asignada" required></div>
        <div><label>Horas de uso</label><input name="horas_uso" required></div>
        <div><label>Estado</label><select name="estado">
            <option>Operativo</option><option>En mantenimiento preventivo</option>
            <option>En mantenimiento correctivo</option><option>Fuera de servicio</option>
        </select></div>
        <div><button name="accion" value="registrar">Registrar</button>
        <button class="sec" name="accion" value="actualizar">Actualizar</button></div>
    </form></div>
    <div class="panel"><h3>Equipos registrados</h3>
    <table><tr><th>Codigo</th><th>Nombre</th><th>Modelo</th><th>Area</th><th>Horas</th><th>Estado</th></tr>{filas}</table></div>
    """
    return pagina("Equipos", contenido, mensaje, error)


@app.route("/preventivo", methods=["GET", "POST"])
def vista_preventivo():
    mensaje = error = ""
    if request.method == "POST":
        accion = request.form.get("accion")
        try:
            if accion == "programar":
                preventivo.programar_mantenimiento(
                    request.form["codigo_equipo"],
                    fecha_iso(request.form["fecha_programada"]),
                    request.form["tipo_servicio"],
                    request.form["descripcion"],
                    request.form.get("responsable", ""),
                    request.form.get("costo", 0),
                )
                mensaje = "Mantenimiento programado."
            elif accion == "iniciar":
                preventivo.iniciar_mantenimiento(request.form["codigo_mantenimiento"])
                mensaje = "Mantenimiento iniciado."
            elif accion == "finalizar":
                fecha = fecha_iso(request.form.get("fecha_realizada", "")) or None
                preventivo.finalizar_mantenimiento(request.form["codigo_mantenimiento"], fecha, request.form.get("observaciones", ""), request.form.get("costo", None))
                mensaje = "Mantenimiento finalizado."
            elif accion == "cancelar":
                preventivo.cancelar_mantenimiento(request.form["codigo_mantenimiento"], request.form.get("observaciones", ""))
                mensaje = "Mantenimiento cancelado."
        except Exception as exc:
            error = str(exc)
    filas = "".join(
        f"<tr><td>{m.get('codigo_mantenimiento','')}</td><td>{m.get('codigo_equipo','')}</td><td>{fecha_pantalla(m.get('fecha_programada'))}</td>"
        f"<td>{m.get('tipo_servicio','')}</td><td>{m.get('estado','')}</td><td>{fecha_pantalla(m.get('fecha_realizada'))}</td><td>{m.get('costo',0)}</td></tr>"
        for m in preventivo.listar_mantenimientos()
    )
    contenido = f"""
    <div class="panel"><h2>Mantenimiento preventivo</h2>
    <form method="post" class="grid">
        <div><label>Codigo mantenimiento</label><input name="codigo_mantenimiento"></div>
        <div><label>Codigo equipo</label><input name="codigo_equipo"></div>
        <div><label>Fecha programada DD/MM/AAAA</label><input name="fecha_programada"></div>
        <div><label>Tipo servicio</label><input name="tipo_servicio"></div>
        <div><label>Descripcion</label><input name="descripcion"></div>
        <div><label>Responsable</label><input name="responsable"></div>
        <div><label>Costo</label><input name="costo" value="0"></div>
        <div><label>Fecha realizada DD/MM/AAAA</label><input name="fecha_realizada"></div>
        <div><label>Observaciones</label><input name="observaciones"></div>
        <div><button name="accion" value="programar">Programar</button>
        <button class="sec" name="accion" value="iniciar">Iniciar</button>
        <button class="sec" name="accion" value="finalizar">Finalizar</button>
        <button class="warn" name="accion" value="cancelar">Cancelar</button></div>
    </form></div>
    <div class="panel"><table><tr><th>Codigo</th><th>Equipo</th><th>Programada</th><th>Servicio</th><th>Estado</th><th>Realizada</th><th>Costo</th></tr>{filas}</table></div>
    """
    return pagina("Preventivo", contenido, mensaje, error)


@app.route("/correctivo", methods=["GET", "POST"])
def vista_correctivo():
    mensaje = error = ""
    if request.method == "POST":
        try:
            lista = correctivo.cargar_correctivos()
            accion = request.form.get("accion")
            if accion == "registrar":
                codigo = request.form.get("codigo_correctivo") or correctivo._generar_codigo_correctivo(lista)
                exito, mensaje = correctivo.registrar_correctivo(
                    lista, equipos.listar_equipos(), codigo, request.form["codigo_equipo"],
                    fecha_iso(request.form["fecha_reporte"]), request.form["descripcion"],
                    request.form["prioridad"], request.form.get("responsable", "Area de mantenimiento"),
                    request.form["estado"], None,
                )
                if not exito:
                    error, mensaje = mensaje, ""
            elif accion == "estado":
                exito, mensaje = correctivo.cambiar_estado_correctivo(lista, request.form["codigo_correctivo"], request.form["estado"], fecha_iso(request.form.get("fecha_solucion", "")) or None)
                if not exito:
                    error, mensaje = mensaje, ""
        except Exception as exc:
            error = str(exc)
    filas = "".join(
        f"<tr><td>{c.get('codigo_correctivo','')}</td><td>{c.get('codigo_equipo','')}</td><td>{fecha_pantalla(c.get('fecha_reporte'))}</td>"
        f"<td>{c.get('prioridad','')}</td><td>{c.get('estado','')}</td><td>{fecha_pantalla(c.get('fecha_solucion'))}</td></tr>"
        for c in correctivo.cargar_correctivos()
    )
    contenido = f"""
    <div class="panel"><h2>Mantenimiento correctivo</h2>
    <form method="post" class="grid">
        <div><label>Codigo correctivo</label><input name="codigo_correctivo"></div>
        <div><label>Codigo equipo</label><input name="codigo_equipo"></div>
        <div><label>Fecha reporte DD/MM/AAAA</label><input name="fecha_reporte"></div>
        <div><label>Descripcion falla</label><input name="descripcion"></div>
        <div><label>Prioridad</label><select name="prioridad"><option>Baja</option><option>Media</option><option>Alta</option><option>Critica</option></select></div>
        <div><label>Estado</label><select name="estado"><option>Reportado</option><option>En reparación</option><option>Resuelto</option><option>Cancelado</option></select></div>
        <div><label>Responsable</label><input name="responsable"></div>
        <div><label>Fecha solucion DD/MM/AAAA</label><input name="fecha_solucion"></div>
        <div><button name="accion" value="registrar">Registrar</button><button class="sec" name="accion" value="estado">Cambiar estado</button></div>
    </form></div>
    <div class="panel"><table><tr><th>Codigo</th><th>Equipo</th><th>Reporte</th><th>Prioridad</th><th>Estado</th><th>Solucion</th></tr>{filas}</table></div>
    """
    return pagina("Correctivo", contenido, mensaje, error)


@app.route("/stock", methods=["GET", "POST"])
def vista_stock():
    mensaje = error = ""
    if request.method == "POST":
        try:
            lista = stock.cargar_stock()
            accion = request.form.get("accion")
            if accion == "registrar":
                exito, mensaje = stock.registrar_repuesto(
                    lista, request.form["codigo"], request.form["nombre"], "Otro", "General",
                    request.form.get("descripcion", "General"), request.form["cantidad"],
                    request.form["stock_minimo"], request.form["precio"], "No especificado",
                )
            elif accion == "entrada":
                exito, mensaje = stock.actualizar_stock(lista, request.form["codigo"], abs(int(request.form["movimiento"])))
            elif accion == "salida":
                exito, mensaje = stock.actualizar_stock(lista, request.form["codigo"], -abs(int(request.form["movimiento"])))
            if not exito:
                error, mensaje = mensaje, ""
        except Exception as exc:
            error = str(exc)
    filas = "".join(
        f"<tr><td>{r.get('codigo_repuesto','')}</td><td>{r.get('nombre','')}</td><td>{r.get('cantidad',0)}</td>"
        f"<td>{r.get('stock_minimo',0)}</td><td>{r.get('precio_unitario',0)}</td><td>{int(r.get('cantidad',0))*float(r.get('precio_unitario',0)):.2f}</td></tr>"
        for r in stock.cargar_stock()
    )
    contenido = f"""
    <div class="panel"><h2>Inventario de repuestos</h2>
    <form method="post" class="grid">
        <div><label>Codigo</label><input name="codigo" required></div>
        <div><label>Nombre</label><input name="nombre"></div>
        <div><label>Descripcion</label><input name="descripcion"></div>
        <div><label>Cantidad</label><input name="cantidad" value="0"></div>
        <div><label>Stock minimo</label><input name="stock_minimo" value="0"></div>
        <div><label>Precio</label><input name="precio" value="0"></div>
        <div><label>Movimiento</label><input name="movimiento" value="0"></div>
        <div><button name="accion" value="registrar">Registrar</button>
        <button class="sec" name="accion" value="entrada">Entrada</button>
        <button class="sec" name="accion" value="salida">Salida</button></div>
    </form></div>
    <div class="panel"><table><tr><th>Codigo</th><th>Nombre</th><th>Cantidad</th><th>Minimo</th><th>Precio</th><th>Valor total</th></tr>{filas}</table></div>
    """
    return pagina("Stock", contenido, mensaje, error)


@app.get("/reportes")
def vista_reportes():
    rep = reportes.generar_reporte_general(reportes.cargar_maquinaria(), reportes.cargar_mantenimientos(), reportes.cargar_correctivos(), reportes.cargar_stock())
    tarjetas = "".join(f"<div class='card'>{k}<strong>{v}</strong></div>" for k, v in {
        "Total equipos": rep.get("total_equipos", 0),
        "Total preventivos": rep.get("total_preventivos", 0),
        "Total correctivos": rep.get("total_correctivos", 0),
        "Repuestos bajo stock": rep.get("repuestos_bajo_stock", 0),
        "Valor inventario": f"{rep.get('valor_total_stock', 0):.2f}",
        "Costo preventivos": f"{rep.get('costo_total_preventivos', 0):.2f}",
        "Correctivos criticos": rep.get("correctivos_prioridad_critica", 0),
    }.items())
    contenido = f"<div class='cards'>{tarjetas}</div>"
    return pagina("Reportes", contenido)


if __name__ == "__main__":
    puerto = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=puerto, debug=False)
