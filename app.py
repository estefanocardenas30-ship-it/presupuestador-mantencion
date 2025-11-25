import streamlit as st
import pandas as pd
from io import BytesIO

# --- CONFIGURACIÓN ---
st.set_page_config(page_title="Presupuestos Pro", layout="wide")
st.title("🏗️ Generador de Presupuestos por Unidad/Medida")

# --- CARGAR DATOS ---
try:
    # Asegúrate de que tu CSV tenga las columnas: Descripcion, Unidad, Precio, Categoria
    df_items = pd.read_csv('items.csv')
    # Normalizamos la columna unidad a minúsculas para evitar errores (M2, m2, Mts)
    df_items['Unidad'] = df_items['Unidad'].astype(str).str.lower().str.strip()
except FileNotFoundError:
    st.error("⚠️ Falta el archivo 'items.csv'")
    st.stop()

if 'presupuesto' not in st.session_state:
    st.session_state['presupuesto'] = []

# --- BARRA LATERAL INTELIGENTE ---
with st.sidebar:
    st.header("Agregar Ítem")
    
    # 1. Buscador
    opciones = df_items['Descripcion'].tolist()
    seleccion = st.selectbox("🔍 Buscar partida o material:", opciones)
    
    # 2. Obtener datos del ítem
    item_data = df_items[df_items['Descripcion'] == seleccion].iloc[0]
    unidad_actual = item_data['Unidad']
    precio_actual = item_data['Precio']
    
    st.markdown("---")
    st.write(f"**Precio Base:** ${precio_actual:,.0f} / {unidad_actual}")

    # 3. LÓGICA DE IDENTIFICACIÓN DE UNIDAD
    # Aquí detectamos qué tipo de unidad es para cambiar la pregunta
    
    label_input = "Cantidad"
    icono = "📦"
    ayuda = "Ingresa el número de unidades"

    if 'm2' in unidad_actual or 'm²' in unidad_actual:
        label_input = "Superficie (m²)"
        icono = "📐"
        ayuda = "Ingresa el ancho x largo total en metros cuadrados."
    elif 'ml' in unidad_actual:
        label_input = "Longitud (ml)"
        icono = "📏"
        ayuda = "Ingresa los metros lineales totales."
    elif 'un' in unidad_actual or 'caja' in unidad_actual or 'global' in unidad_actual:
        label_input = "Cantidad (Unidades)"
        icono = "🔢"
    
    # Input dinámico
    cantidad = st.number_input(
        f"{icono} {label_input}", 
        min_value=0.1, 
        value=1.0, 
        step=0.1,
        help=ayuda
    )
    
    # Cálculo previo
    total_linea = precio_actual * cantidad
    st.caption(f"Subtotal partida: **${total_linea:,.0f}**")

    # Botón Agregar
    if st.button("➕ Agregar Línea", use_container_width=True):
        nuevo_item = {
            "Descripción": item_data['Descripcion'],
            "Categoría": item_data['Categoria'],
            "Tipo Unidad": unidad_actual.upper(), # Para que se vea bonito en la tabla
            "Medida/Cant.": cantidad,
            "Precio Unit.": precio_actual,
            "Total": total_linea
        }
        st.session_state['presupuesto'].append(nuevo_item)
        st.success("¡Agregado!")

# --- VISTA PRINCIPAL ---
st.subheader("📋 Detalle del Presupuesto")

if len(st.session_state['presupuesto']) > 0:
    df_presupuesto = pd.DataFrame(st.session_state['presupuesto'])
    
    # Formateo visual de la tabla
    st.dataframe(
        df_presupuesto, 
        use_container_width=True,
        column_config={
            "Precio Unit.": st.column_config.NumberColumn(format="$%d"),
            "Total": st.column_config.NumberColumn(format="$%d"),
            "Medida/Cant.": st.column_config.NumberColumn(format="%.2f"),
        }
    )
    
    # Totales
    subtotal = df_presupuesto['Total'].sum()
    st.divider()
    c1, c2, c3 = st.columns(3)
    c1.metric("Costo Directo (Neto)", f"${subtotal:,.0f}")
    c2.metric("IVA (19%)", f"${subtotal*0.19:,.0f}")
    c3.metric("TOTAL A COBRAR", f"${subtotal*1.19:,.0f}")

    # Exportar
    def to_excel(df):
        output = BytesIO()
        with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
            df.to_excel(writer, index=False, sheet_name='Presupuesto')
            # Ajustar ancho de columnas automáticamente
            worksheet = writer.sheets['Presupuesto']
            for idx, col in enumerate(df.columns):
                max_len = max(df[col].astype(str).map(len).max(), len(col)) + 2
                worksheet.set_column(idx, idx, max_len)
        return output.getvalue()

    st.download_button(
        "📥 Descargar Excel",
        data=to_excel(df_presupuesto),
        file_name='presupuesto_obra.xlsx'
    )
    
    if st.button("🗑️ Limpiar"):
        st.session_state['presupuesto'] = []
        st.rerun()
else:
    st.info("👈 Selecciona un ítem (m2, ml o un) en la barra lateral para comenzar.")