"""Interfaz web Flask del sistema de maquinaria."""

from __future__ import annotations

from datetime import datetime
from functools import wraps
import os

from flask import Flask, Response, flash, redirect, render_template, request, session, url_for

import correctivo
import equipos
import preventivo
import reportes
import stock


app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "cambiar-esta-clave-en-produccion")

USUARIO_ADMIN = os.environ.get("APP_USER", "admin")
CLAVE_ADMIN = os.environ.get("APP_PASSWORD", "maquinaria2026")


def login_requerido(funcion):
    @wraps(funcion)
    def envoltura(*args, **kwargs):
        if not session.get("autenticado"):
            return redirect(url_for("login"))
        return funcion(*args, **kwargs)

    return envoltura


def fecha_iso(fecha: str, obligatoria: bool = True) -> str | None:
    texto = str(fecha or "").strip()
    if not texto:
        if obligatoria:
            raise ValueError("La fecha es obligatoria.")
        return None
    try:
        return datetime.strptime(texto, "%d/%m/%Y").strftime("%Y-%m-%d")
    except ValueError as error:
        raise ValueError("La fecha debe tener formato DD/MM/AAAA.") from error


def fecha_pantalla(fecha) -> str:
    if fecha in (None, ""):
        return ""
    try:
        return datetime.strptime(str(fecha), "%Y-%m-%d").strftime("%d/%m/%Y")
    except ValueError:
        return str(fecha)


def estado_preventivo_modulo(estado: str | None) -> str | None:
    if not estado:
        return None
    return "Completado" if estado == "Finalizado" else estado


def estado_preventivo_pantalla(estado: object) -> str:
    return "Finalizado" if estado == "Completado" else str(estado or "")


def estado_correctivo_modulo(estado: str) -> str:
    return {"En proceso": "En reparacion"}.get(estado, estado)


def estado_correctivo_pantalla(estado: object) -> str:
    return "En proceso" if str(estado) in {"En revision", "En reparacion", "En reparación"} else str(estado or "")


def cargar_reporte() -> dict:
    lista_equipos = reportes.cargar_maquinaria()
    lista_preventivos = reportes.cargar_mantenimientos()
    lista_correctivos = reportes.cargar_correctivos()
    lista_stock = reportes.cargar_stock()
    resumen = reportes.generar_reporte_general(
        lista_equipos,
        lista_preventivos,
        lista_correctivos,
        lista_stock,
    )
    costo_correctivo = sum(reportes.obtener_numero(item, ("costo", "costo_total", "valor")) for item in lista_correctivos)
    resumen["correctivos_abiertos"] = sum(
        1 for item in lista_correctivos
        if item.get("estado") not in {"Resuelto", "Cancelado"}
    )
    resumen["costo_total_correctivos"] = costo_correctivo
    resumen["costo_total_mantenimiento"] = costo_correctivo + resumen.get("costo_total_preventivos", 0)
    return resumen


@app.context_processor
def utilidades_templates():
    return {
        "fecha_pantalla": fecha_pantalla,
        "estado_preventivo_pantalla": estado_preventivo_pantalla,
        "estado_correctivo_pantalla": estado_correctivo_pantalla,
    }


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        usuario = request.form.get("usuario", "")
        clave = request.form.get("clave", "")
        if usuario == USUARIO_ADMIN and clave == CLAVE_ADMIN:
            session["autenticado"] = True
            session["usuario"] = usuario
            flash("Bienvenido al sistema.", "ok")
            return redirect(url_for("inicio"))
        flash("Usuario o contrasena incorrectos.", "error")
    return render_template("login.html")


@app.get("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.get("/")
@login_requerido
def inicio():
    resumen = cargar_reporte()
    return render_template("inicio.html", resumen=resumen, active="inicio")


@app.route("/equipos", methods=["GET", "POST"])
@login_requerido
def vista_equipos():
    equipo_encontrado = None
    if request.method == "POST":
        accion = request.form.get("accion", "")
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
                flash("Equipo registrado correctamente.", "ok")
            elif accion == "actualizar":
                equipos.actualizar_datos_tecnicos(
                    request.form["codigo"],
                    horas_uso=request.form["horas_uso"],
                    modelo=request.form["modelo"],
                    area_asignada=request.form["area_asignada"],
                    estado=request.form["estado"],
                )
                flash("Equipo actualizado correctamente.", "ok")
            elif accion == "buscar":
                equipo_encontrado = equipos.buscar_equipo(request.form["codigo"])
                if equipo_encontrado is None:
                    flash("No existe un equipo con ese codigo.", "error")
        except (ValueError, OSError) as error:
            flash(str(error), "error")
    return render_template(
        "equipos.html",
        equipos=equipos.listar_equipos(),
        equipo_encontrado=equipo_encontrado,
        active="equipos",
    )


@app.route("/preventivo", methods=["GET", "POST"])
@login_requerido
def vista_preventivo():
    mantenimiento_encontrado = None
    if request.method == "POST":
        accion = request.form.get("accion", "")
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
                flash("Mantenimiento preventivo programado.", "ok")
            elif accion == "buscar":
                mantenimiento_encontrado = preventivo.buscar_mantenimiento(request.form["codigo_mantenimiento"])
                if mantenimiento_encontrado is None:
                    flash("No existe un mantenimiento con ese codigo.", "error")
            elif accion == "iniciar":
                preventivo.iniciar_mantenimiento(request.form["codigo_mantenimiento"])
                flash("Mantenimiento iniciado.", "ok")
            elif accion == "finalizar":
                preventivo.finalizar_mantenimiento(
                    request.form["codigo_mantenimiento"],
                    fecha_iso(request.form.get("fecha_realizada", ""), obligatoria=False),
                    request.form.get("observaciones", ""),
                    request.form.get("costo", None),
                )
                flash("Mantenimiento finalizado.", "ok")
            elif accion == "cancelar":
                preventivo.cancelar_mantenimiento(
                    request.form["codigo_mantenimiento"],
                    request.form.get("observaciones", ""),
                )
                flash("Mantenimiento cancelado.", "ok")
        except (ValueError, OSError) as error:
            flash(str(error), "error")
    return render_template(
        "preventivo.html",
        mantenimientos=preventivo.listar_mantenimientos(),
        mantenimiento_encontrado=mantenimiento_encontrado,
        active="preventivo",
    )


@app.route("/correctivo", methods=["GET", "POST"])
@login_requerido
def vista_correctivo():
    correctivo_encontrado = None
    if request.method == "POST":
        accion = request.form.get("accion", "")
        try:
            lista = correctivo.cargar_correctivos()
            if accion == "registrar":
                codigo = request.form.get("codigo_correctivo") or correctivo._generar_codigo_correctivo(lista)
                exito, mensaje = correctivo.registrar_correctivo(
                    lista,
                    equipos.listar_equipos(),
                    codigo,
                    request.form["codigo_equipo"],
                    fecha_iso(request.form["fecha_reporte"]),
                    request.form["descripcion"],
                    request.form["prioridad"],
                    request.form.get("responsable", "Area de mantenimiento"),
                    estado_correctivo_modulo(request.form["estado"]),
                    fecha_iso(request.form.get("fecha_solucion", ""), obligatoria=False),
                )
                flash(mensaje, "ok" if exito else "error")
            elif accion == "buscar":
                correctivo_encontrado = correctivo.buscar_correctivo_por_codigo(lista, request.form["codigo_correctivo"])
                if correctivo_encontrado is None:
                    flash("No existe un correctivo con ese codigo.", "error")
            elif accion in {"estado", "resolver"}:
                estado = "Resuelto" if accion == "resolver" else estado_correctivo_modulo(request.form["estado"])
                exito, mensaje = correctivo.cambiar_estado_correctivo(
                    lista,
                    request.form["codigo_correctivo"],
                    estado,
                    fecha_iso(request.form.get("fecha_solucion", ""), obligatoria=False),
                )
                if exito:
                    actualizar_extra_correctivo(request.form["codigo_correctivo"])
                flash(mensaje, "ok" if exito else "error")
        except (ValueError, OSError) as error:
            flash(str(error), "error")
    return render_template(
        "correctivo.html",
        correctivos=correctivo.cargar_correctivos(),
        correctivo_encontrado=correctivo_encontrado,
        active="correctivo",
    )


def actualizar_extra_correctivo(codigo_correctivo: str) -> None:
    lista = correctivo.cargar_correctivos()
    item = correctivo.buscar_correctivo_por_codigo(lista, codigo_correctivo)
    if item is None:
        return
    solucion = request.form.get("solucion", "").strip()
    costo = request.form.get("costo", "").strip()
    if solucion:
        item["solucion"] = solucion
    if costo:
        item["costo"] = float(costo)
    correctivo.guardar_correctivos(lista)


@app.route("/stock", methods=["GET", "POST"])
@login_requerido
def vista_stock():
    repuesto_encontrado = None
    if request.method == "POST":
        accion = request.form.get("accion", "")
        try:
            lista = stock.cargar_stock()
            if accion == "registrar":
                exito, mensaje = stock.registrar_repuesto(
                    lista,
                    request.form["codigo"],
                    request.form["nombre"],
                    "Otro",
                    "General",
                    request.form.get("descripcion", "General"),
                    request.form["cantidad"],
                    request.form["stock_minimo"],
                    request.form["precio"],
                    "No especificado",
                )
                guardar_descripcion_repuesto(request.form["codigo"], request.form.get("descripcion", ""))
                flash(mensaje, "ok" if exito else "error")
            elif accion == "buscar":
                repuesto_encontrado = stock.buscar_repuesto_por_codigo(lista, request.form["codigo"])
                if repuesto_encontrado is None:
                    flash("No existe un repuesto con ese codigo.", "error")
            elif accion == "actualizar":
                repuesto = stock.buscar_repuesto_por_codigo(lista, request.form["codigo"])
                if repuesto is None:
                    raise ValueError("No existe un repuesto con ese codigo.")
                repuesto["nombre"] = request.form["nombre"].strip()
                repuesto["descripcion"] = request.form.get("descripcion", "").strip()
                repuesto["modelo_compatible"] = repuesto["descripcion"] or "General"
                repuesto["cantidad"] = int(request.form["cantidad"])
                repuesto["stock_minimo"] = int(request.form["stock_minimo"])
                repuesto["precio_unitario"] = float(request.form["precio"])
                stock.guardar_stock(lista)
                flash("Repuesto actualizado correctamente.", "ok")
            elif accion in {"entrada", "salida"}:
                movimiento = abs(int(request.form["movimiento"]))
                if movimiento <= 0:
                    raise ValueError("La cantidad del movimiento debe ser mayor que cero.")
                if accion == "salida":
                    movimiento *= -1
                exito, mensaje = stock.actualizar_stock(lista, request.form["codigo"], movimiento)
                flash(mensaje, "ok" if exito else "error")
        except (ValueError, OSError) as error:
            flash(str(error), "error")
    lista_stock = stock.cargar_stock()
    return render_template(
        "stock.html",
        repuestos=lista_stock,
        bajos=stock.listar_repuestos_bajo_stock(lista_stock),
        repuesto_encontrado=repuesto_encontrado,
        active="stock",
    )


def guardar_descripcion_repuesto(codigo: str, descripcion: str) -> None:
    lista = stock.cargar_stock()
    repuesto = stock.buscar_repuesto_por_codigo(lista, codigo)
    if repuesto:
        repuesto["descripcion"] = descripcion.strip()
        stock.guardar_stock(lista)


@app.get("/reportes")
@login_requerido
def vista_reportes():
    resumen = cargar_reporte()
    lista_stock = reportes.cargar_stock()
    stock_bajo = [
        item for item in lista_stock
        if reportes.obtener_numero(item, ("cantidad", "stock")) <= reportes.obtener_numero(item, ("stock_minimo", "minimo"))
    ]
    return render_template("reportes.html", resumen=resumen, stock_bajo=stock_bajo, active="reportes")


@app.get("/reportes/exportar")
@login_requerido
def exportar_reporte():
    resumen = cargar_reporte()
    lineas = ["REPORTE GENERAL DE MAQUINARIA", f"Generado: {datetime.now().strftime('%d/%m/%Y %H:%M')}", ""]
    for clave, valor in resumen.items():
        lineas.append(f"{clave};{valor}")
    contenido = "\n".join(lineas)
    return Response(
        contenido,
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=reporte_maquinaria.csv"},
    )


if __name__ == "__main__":
    puerto = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=puerto, debug=False)
