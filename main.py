import streamlit as st
import pandas as pd
import sqlite3
from io import BytesIO
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm

st.set_page_config(page_title="TRABALHO CIENCIAS CONTABEIS", layout="wide")

DB = "folha_v7_14.db"
IVA_RATE = 0.12

# Banco de dados
def get_conn():
    return sqlite3.connect(DB, check_same_thread=False)

def init_db():
    conn = get_conn(); c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS employees (
        id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, cpf TEXT, role TEXT,
        admission TEXT, salary_bruto REAL, dependents INTEGER DEFAULT 0, benefits REAL DEFAULT 0, other_deductions REAL DEFAULT 0)""")
    c.execute("""CREATE TABLE IF NOT EXISTS services (
        id INTEGER PRIMARY KEY AUTOINCREMENT, description TEXT, value REAL, created_at TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT, description TEXT, quantity INTEGER DEFAULT 0, unit_value REAL DEFAULT 0, created_at TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS sales (
        id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT, ref_id INTEGER, qty INTEGER, total REAL, created_at TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS costs (
        id INTEGER PRIMARY KEY AUTOINCREMENT, description TEXT, amount REAL, kind TEXT, created_at TEXT)""")
    conn.commit(); conn.close()

init_db()

# Funções de cálculo
INSS_BRACKETS = [(1518.00,0.075),(2793.88,0.09),(4190.83,0.12),(8157.41,0.14)]
IR_TABLE = [(0.00,2428.80,0.0,0.0),(2428.81,2826.65,0.075,182.16),(2826.66,3751.05,0.15,394.16),
            (3751.06,4664.68,0.225,675.49),(4664.69,float('inf'),0.275,908.73)]
DEPENDENT_DEDUCTION = 189.59

def calc_inss(salary):
    total=0.0; prev=0.0; details=[]
    for limit, rate in INSS_BRACKETS:
        if salary>prev:
            taxable=min(limit-prev, max(0.0, salary-prev))
            amount=round(taxable*rate,2)
            details.append({"from":prev,"to":limit,"rate":rate,"taxable":taxable,"amount":amount})
            total+=amount; prev=limit
        else: break
    return round(total,2), details

def calc_irrf(salary, inss, other_deductions, dependents):
    base=salary-inss-other_deductions-dependents*DEPENDENT_DEDUCTION
    base=round(max(base,0.0),2)
    for low, high, rate, parcela in IR_TABLE:
        if low<=base<=high:
            ir=round(max(base*rate-parcela,0.0),2)
            return ir, rate, parcela, base
    return 0.0, 0.0, 0.0, base

def money(v):
    try: return f'R$ {v:,.2f}'.replace(',', 'TEMP').replace('.', ',').replace('TEMP','.')
    except: return 'R$ 0,00'

# Funções PDF
def generate_holerite_pdf(emp):
    buffer=BytesIO()
    doc=SimpleDocTemplate(buffer,pagesize=A4,rightMargin=12*mm,leftMargin=12*mm,topMargin=12*mm,bottomMargin=12*mm)
    elems=[]
    elems.append(Paragraph("Holerite - Folha de Pagamento",ParagraphStyle('title',fontSize=14,alignment=1,textColor=colors.HexColor("#0B5FFF"))))
    elems.append(Spacer(1,6))
    salary=float(emp.get('salary_bruto') or 0.0)
    inss_total, inss_details=calc_inss(salary)
    other=float(emp.get('other_deductions') or 0.0)
    dependents=int(emp.get('dependents') or 0)
    ir_total, ir_rate, ir_parcela, base_ir=calc_irrf(salary,inss_total,other,dependents)
    rows=[["Descrição","Proventos","Descontos"],["Salário Base",money(salary),""],
          ["INSS","",""+money(inss_total)],["IRRF","",""+money(ir_total)]]
    t=Table(rows,colWidths=[90*mm,45*mm,45*mm])
    t.setStyle(TableStyle([("BACKGROUND",(0,0),(2,0),colors.HexColor("#0B5FFF")),
                           ("TEXTCOLOR",(0,0),(2,0),colors.white),
                           ("ALIGN",(1,1),(-1,-1),"RIGHT"),
                           ("GRID",(0,0),(-1,-1),0.25,colors.HexColor("#DDDDDD"))]))
    elems.append(t); doc.build(elems); buffer.seek(0)
    return buffer

def generate_dre_pdf(dre):
    buffer=BytesIO()
    doc=SimpleDocTemplate(buffer,pagesize=A4,rightMargin=12*mm,leftMargin=12*mm,topMargin=12*mm,bottomMargin=12*mm)
    elems=[]
    elems.append(Paragraph("DRE - Lucro Real",ParagraphStyle('title',fontSize=14,alignment=1,textColor=colors.HexColor("#063A7A"))))
    elems.append(Spacer(1,6))
    rows=[[Paragraph("Item",ParagraphStyle('n',fontSize=9)),Paragraph("Valor",ParagraphStyle('n',fontSize=9))]]
    for k,v in dre.items():
        rows.append([Paragraph(k,ParagraphStyle('n',fontSize=9)),Paragraph(money(v),ParagraphStyle('n',fontSize=9,alignment=2))])
    t=Table(rows,colWidths=[120*mm,50*mm])
    t.setStyle(TableStyle([("GRID",(0,0),(-1,-1),0.25,colors.HexColor("#DDDDDD"))]))
    elems.append(t); doc.build(elems); buffer.seek(0)
    return buffer

st.title("TRABALHO CIENCIAS CONTABEIS")
st.write("App completo de Folha e DRE - v7.14 (único arquivo)")
