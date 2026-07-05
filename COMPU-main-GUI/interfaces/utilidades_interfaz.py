"""Utilidades compartidas para las pantallas Tkinter."""

from __future__ import annotations

import math
from datetime import datetime
from tkinter import messagebox, ttk


def centrar_ventana(ventana, ancho: int = 900, alto: int = 600) -> None:
    ventana.update_idletasks()
    x = (ventana.winfo_screenwidth() - ancho) // 2
    y = (ventana.winfo_screenheight() - alto) // 2
    ventana.geometry(f"{ancho}x{alto}+{x}+{y}")


def configurar_estilos() -> None:
    estilo = ttk.Style()
    estilo.theme_use("clam")
    estilo.configure("TFrame", background="#f4f6f8")
    estilo.configure("TLabel", background="#f4f6f8", font=("Segoe UI", 10))
    estilo.configure("Titulo.TLabel", font=("Segoe UI", 18, "bold"), foreground="#1f2937")
    estilo.configure("Subtitulo.TLabel", font=("Segoe UI", 12, "bold"), foreground="#374151")
    estilo.configure("TButton", font=("Segoe UI", 10), padding=6)
    estilo.configure("Treeview", rowheight=25, font=("Segoe UI", 9))
    estilo.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"))
    estilo.configure("Tarjeta.TFrame", background="#ffffff", relief="solid", borderwidth=1)
    estilo.configure("Tarjeta.TLabel", background="#ffffff", font=("Segoe UI", 10))
    estilo.configure("Valor.TLabel", background="#ffffff", font=("Segoe UI", 16, "bold"))


def mostrar_error(error: Exception | str) -> None:
    messagebox.showerror("Error", str(error))


def mostrar_info(mensaje: str) -> None:
    messagebox.showinfo("Informacion", mensaje)


def confirmar(mensaje: str) -> bool:
    return messagebox.askyesno("Confirmar", mensaje)


def fecha_a_iso(fecha: str, obligatorio: bool = True) -> str | None:
    texto = str(fecha).strip()
    if not texto:
        if obligatorio:
            raise ValueError("La fecha es obligatoria.")
        return None
    try:
        return datetime.strptime(texto, "%d/%m/%Y").strftime("%Y-%m-%d")
    except ValueError as error:
        raise ValueError("La fecha debe tener formato DD/MM/AAAA.") from error


def fecha_a_pantalla(fecha: object) -> str:
    if fecha in (None, ""):
        return ""
    try:
        return datetime.strptime(str(fecha), "%Y-%m-%d").strftime("%d/%m/%Y")
    except ValueError:
        return str(fecha)


def validar_float(valor: object, nombre: str) -> float:
    try:
        numero = float(valor)
    except (TypeError, ValueError) as error:
        raise ValueError(f"El campo {nombre} debe ser numerico.") from error
    if not math.isfinite(numero) or numero < 0:
        raise ValueError(f"El campo {nombre} debe ser mayor o igual a cero.")
    return numero


def validar_entero(valor: object, nombre: str) -> int:
    try:
        numero = int(valor)
    except (TypeError, ValueError) as error:
        raise ValueError(f"El campo {nombre} debe ser un entero.") from error
    if numero < 0:
        raise ValueError(f"El campo {nombre} debe ser mayor o igual a cero.")
    return numero


def limpiar_treeview(tabla: ttk.Treeview) -> None:
    for item in tabla.get_children():
        tabla.delete(item)


def crear_tabla(contenedor, columnas: tuple[str, ...], encabezados: tuple[str, ...]) -> ttk.Treeview:
    marco = ttk.Frame(contenedor)
    marco.pack(fill="both", expand=True)
    tabla = ttk.Treeview(marco, columns=columnas, show="headings")
    barra_y = ttk.Scrollbar(marco, orient="vertical", command=tabla.yview)
    barra_x = ttk.Scrollbar(marco, orient="horizontal", command=tabla.xview)
    tabla.configure(yscrollcommand=barra_y.set, xscrollcommand=barra_x.set)
    tabla.grid(row=0, column=0, sticky="nsew")
    barra_y.grid(row=0, column=1, sticky="ns")
    barra_x.grid(row=1, column=0, sticky="ew")
    marco.columnconfigure(0, weight=1)
    marco.rowconfigure(0, weight=1)
    for columna, encabezado in zip(columnas, encabezados):
        tabla.heading(columna, text=encabezado)
        tabla.column(columna, width=120, anchor="center")
    return tabla
