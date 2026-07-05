"""Interfaz grafica para mantenimiento correctivo."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

import correctivo
import equipos
from interfaces.utilidades_interfaz import (
    centrar_ventana,
    crear_tabla,
    fecha_a_iso,
    fecha_a_pantalla,
    limpiar_treeview,
    mostrar_error,
    mostrar_info,
    validar_float,
)


PRIORIDADES = ("Baja", "Media", "Alta", "Crítica")
ESTADOS = ("Reportado", "En proceso", "Resuelto", "Cancelado")


def _estado_modulo(estado: str) -> str:
    return "En reparación" if estado == "En proceso" else estado


def _estado_pantalla(estado: object) -> str:
    return "En proceso" if estado in {"En revisión", "En reparación"} else str(estado or "")


def abrir_interfaz_correctivo(maestro) -> tk.Toplevel:
    return VentanaCorrectivo(maestro)


class VentanaCorrectivo(tk.Toplevel):
    def __init__(self, maestro) -> None:
        super().__init__(maestro)
        self.title("Mantenimiento correctivo")
        centrar_ventana(self, 1080, 660)
        self.variables = {
            "codigo": tk.StringVar(),
            "equipo": tk.StringVar(),
            "descripcion": tk.StringVar(),
            "prioridad": tk.StringVar(value="Media"),
            "fecha_reporte": tk.StringVar(),
            "estado": tk.StringVar(value="Reportado"),
            "solucion": tk.StringVar(),
            "fecha_solucion": tk.StringVar(),
            "costo": tk.StringVar(value="0"),
            "responsable": tk.StringVar(value="Area de mantenimiento"),
        }
        self._crear_formulario()
        self._crear_tabla()
        self.listar()

    def _crear_formulario(self) -> None:
        contenedor = ttk.Frame(self, padding=14)
        contenedor.pack(fill="x")
        formulario = ttk.LabelFrame(contenedor, text="Datos del correctivo", padding=12)
        formulario.pack(fill="x")
        campos = (
            ("Codigo correctivo", "codigo"),
            ("Codigo equipo", "equipo"),
            ("Descripcion falla", "descripcion"),
            ("Fecha reporte", "fecha_reporte"),
            ("Solucion", "solucion"),
            ("Fecha solucion", "fecha_solucion"),
            ("Costo", "costo"),
            ("Responsable", "responsable"),
        )
        for indice, (etiqueta, clave) in enumerate(campos):
            fila = indice // 4
            columna = (indice % 4) * 2
            ttk.Label(formulario, text=etiqueta).grid(row=fila, column=columna, sticky="w", padx=4, pady=5)
            ttk.Entry(formulario, textvariable=self.variables[clave], width=22).grid(
                row=fila, column=columna + 1, sticky="ew", padx=4, pady=5
            )
        ttk.Label(formulario, text="Prioridad").grid(row=2, column=0, sticky="w", padx=4, pady=5)
        ttk.Combobox(
            formulario,
            textvariable=self.variables["prioridad"],
            values=PRIORIDADES,
            state="readonly",
            width=20,
        ).grid(row=2, column=1, sticky="ew", padx=4, pady=5)
        ttk.Label(formulario, text="Estado").grid(row=2, column=2, sticky="w", padx=4, pady=5)
        ttk.Combobox(
            formulario,
            textvariable=self.variables["estado"],
            values=ESTADOS,
            state="readonly",
            width=20,
        ).grid(row=2, column=3, sticky="ew", padx=4, pady=5)

        botones = ttk.Frame(contenedor)
        botones.pack(fill="x", pady=10)
        acciones = (
            ("Registrar falla", self.registrar),
            ("Buscar", self.buscar),
            ("Listar", self.listar),
            ("Cambiar estado", self.cambiar_estado),
            ("Registrar solucion", self.registrar_solucion),
            ("Marcar resuelto", self.resolver),
            ("Limpiar", self.limpiar),
        )
        for texto, comando in acciones:
            ttk.Button(botones, text=texto, width=16, command=comando).pack(side="left", padx=3)

    def _crear_tabla(self) -> None:
        marco = ttk.Frame(self, padding=(14, 0, 14, 14))
        marco.pack(fill="both", expand=True)
        columnas = ("codigo", "equipo", "fecha", "prioridad", "estado", "costo", "solucion")
        encabezados = ("Codigo", "Equipo", "Fecha", "Prioridad", "Estado", "Costo", "Solucion")
        self.tabla = crear_tabla(marco, columnas, encabezados)
        self.tabla.bind("<<TreeviewSelect>>", self.cargar_seleccion)

    def registrar(self) -> None:
        try:
            lista = correctivo.cargar_correctivos()
            codigo = self.variables["codigo"].get().strip()
            if not codigo:
                codigo = correctivo._generar_codigo_correctivo(lista)
            exito, mensaje = correctivo.registrar_correctivo(
                lista,
                equipos.listar_equipos(),
                codigo,
                self.variables["equipo"].get(),
                fecha_a_iso(self.variables["fecha_reporte"].get()),
                self.variables["descripcion"].get(),
                self.variables["prioridad"].get(),
                self.variables["responsable"].get() or "Area de mantenimiento",
                _estado_modulo(self.variables["estado"].get()),
                fecha_a_iso(self.variables["fecha_solucion"].get(), obligatorio=False),
            )
            if not exito:
                mostrar_error(mensaje)
                return
            self._actualizar_campos_extra(codigo)
            mostrar_info(mensaje)
            self.listar()
        except (ValueError, OSError) as error:
            mostrar_error(error)

    def buscar(self) -> None:
        correctivo_encontrado = correctivo.buscar_correctivo_por_codigo(
            correctivo.cargar_correctivos(),
            self.variables["codigo"].get(),
        )
        if correctivo_encontrado is None:
            mostrar_error("No existe un correctivo con ese codigo.")
            return
        self._cargar_correctivo(correctivo_encontrado)

    def listar(self) -> None:
        try:
            limpiar_treeview(self.tabla)
            for item in correctivo.cargar_correctivos():
                self.tabla.insert("", "end", values=self._valores_tabla(item))
        except (ValueError, OSError) as error:
            mostrar_error(error)

    def cambiar_estado(self) -> None:
        try:
            lista = correctivo.cargar_correctivos()
            estado = _estado_modulo(self.variables["estado"].get())
            fecha = fecha_a_iso(self.variables["fecha_solucion"].get(), obligatorio=False)
            exito, mensaje = correctivo.cambiar_estado_correctivo(lista, self.variables["codigo"].get(), estado, fecha)
            if not exito:
                mostrar_error(mensaje)
                return
            self._actualizar_campos_extra(self.variables["codigo"].get())
            mostrar_info(mensaje)
            self.listar()
        except (ValueError, OSError) as error:
            mostrar_error(error)

    def registrar_solucion(self) -> None:
        try:
            if not self.variables["solucion"].get().strip():
                raise ValueError("La solucion es obligatoria.")
            if not fecha_a_iso(self.variables["fecha_solucion"].get(), obligatorio=True):
                return
            self._actualizar_campos_extra(self.variables["codigo"].get())
            mostrar_info("Solucion registrada correctamente.")
            self.listar()
        except (ValueError, OSError) as error:
            mostrar_error(error)

    def resolver(self) -> None:
        if not self.variables["solucion"].get().strip():
            mostrar_error("Para resolver, la solucion es obligatoria.")
            return
        self.variables["estado"].set("Resuelto")
        self.cambiar_estado()

    def limpiar(self) -> None:
        for variable in self.variables.values():
            variable.set("")
        self.variables["prioridad"].set("Media")
        self.variables["estado"].set("Reportado")
        self.variables["costo"].set("0")
        self.variables["responsable"].set("Area de mantenimiento")

    def cargar_seleccion(self, _evento=None) -> None:
        seleccionado = self.tabla.selection()
        if not seleccionado:
            return
        codigo = self.tabla.item(seleccionado[0], "values")[0]
        encontrado = correctivo.buscar_correctivo_por_codigo(correctivo.cargar_correctivos(), codigo)
        if encontrado:
            self._cargar_correctivo(encontrado)

    def _actualizar_campos_extra(self, codigo: str) -> None:
        lista = correctivo.cargar_correctivos()
        item = correctivo.buscar_correctivo_por_codigo(lista, codigo)
        if item is None:
            raise ValueError("No existe un correctivo con ese codigo.")
        fecha_solucion = fecha_a_iso(self.variables["fecha_solucion"].get(), obligatorio=False)
        fecha_reporte = str(item.get("fecha_reporte", ""))
        if fecha_solucion and fecha_solucion < fecha_reporte:
            raise ValueError("La fecha de solucion no puede ser anterior a la fecha del reporte.")
        item["solucion"] = self.variables["solucion"].get().strip()
        item["costo"] = validar_float(self.variables["costo"].get() or 0, "costo")
        if fecha_solucion:
            item["fecha_solucion"] = fecha_solucion
        correctivo.guardar_correctivos(lista)

    def _valores_tabla(self, item: dict) -> tuple:
        return (
            item.get("codigo_correctivo", ""),
            item.get("codigo_equipo", ""),
            fecha_a_pantalla(item.get("fecha_reporte")),
            item.get("prioridad", ""),
            _estado_pantalla(item.get("estado")),
            item.get("costo", 0),
            item.get("solucion", ""),
        )

    def _cargar_correctivo(self, item: dict) -> None:
        self.variables["codigo"].set(item.get("codigo_correctivo", ""))
        self.variables["equipo"].set(item.get("codigo_equipo", ""))
        self.variables["descripcion"].set(item.get("descripcion", ""))
        self.variables["prioridad"].set("Crítica" if item.get("prioridad") in {"CrÃ­tica", "Critica"} else item.get("prioridad", "Media"))
        self.variables["fecha_reporte"].set(fecha_a_pantalla(item.get("fecha_reporte")))
        self.variables["estado"].set(_estado_pantalla(item.get("estado")))
        self.variables["solucion"].set(item.get("solucion", ""))
        self.variables["fecha_solucion"].set(fecha_a_pantalla(item.get("fecha_solucion")))
        self.variables["costo"].set(str(item.get("costo", 0)))
        self.variables["responsable"].set(item.get("responsable", "Area de mantenimiento"))
