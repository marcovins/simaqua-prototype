#!/usr/bin/env python3
"""Gera os artefatos finais do projeto de prototipagem."""

from __future__ import annotations

import math
import os
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import trimesh
from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate, Frame, PageBreak, PageTemplate, Paragraph, Spacer, Table,
    NextPageTemplate,
    TableStyle, Image, KeepTogether, HRFlowable,
)

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "pdf"
ASSETS = OUT / "assets"
OUT.mkdir(parents=True, exist_ok=True)
ASSETS.mkdir(parents=True, exist_ok=True)

NAVY = colors.HexColor("#12304A")
BLUE = colors.HexColor("#1976A3")
CYAN = colors.HexColor("#27A9C5")
LIGHT = colors.HexColor("#EAF4F8")
PALE = colors.HexColor("#F5F8FA")
GREEN = colors.HexColor("#2E8B57")
AMBER = colors.HexColor("#F4A261")
RED = colors.HexColor("#C94C4C")
GRAY = colors.HexColor("#52606D")

FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")
pdfmetrics.registerFont(TTFont("DejaVu", str(FONT_DIR / "DejaVuSans.ttf")))
pdfmetrics.registerFont(TTFont("DejaVu-Bold", str(FONT_DIR / "DejaVuSans-Bold.ttf")))
pdfmetrics.registerFont(TTFont("DejaVu-Oblique", str(FONT_DIR / "DejaVuSans-Oblique.ttf")))


def save_architecture(path: Path) -> None:
    fig, ax = plt.subplots(figsize=(14, 6.5))
    ax.set_xlim(0, 14); ax.set_ylim(0, 7); ax.axis("off")
    fig.patch.set_facecolor("white")

    def box(x, y, w, h, title, lines, fc, ec="#1976A3"):
        from matplotlib.patches import FancyBboxPatch
        p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.03,rounding_size=0.12",
                           facecolor=fc, edgecolor=ec, linewidth=1.6)
        ax.add_patch(p)
        ax.text(x+w/2, y+h-0.28, title, ha="center", va="top", weight="bold", fontsize=10, color="#12304A")
        ax.text(x+w/2, y+h/2-0.12, "\n".join(lines), ha="center", va="center", fontsize=8.5, color="#273746")
    def arrow(x1,y1,x2,y2,label=""):
        ax.annotate("", xy=(x2,y2), xytext=(x1,y1), arrowprops=dict(arrowstyle="->", lw=1.6, color="#1976A3"))
        if label: ax.text((x1+x2)/2, (y1+y2)/2+0.15, label, ha="center", fontsize=7.5, color="#52606D")

    box(.4, 4.9, 2.35, 1.45, "SENSORAMENTO", ["JSN-SR04T: nível", "2x YF-S201: vazão", "DHT22: ambiente"], "#EAF4F8")
    box(.4, 2.7, 2.35, 1.25, "ALIMENTAÇÃO", ["Fonte 5 V / 2 A", "proteção + GND comum"], "#FFF5E8", "#D9872C")
    box(3.35, 3.75, 2.5, 2.0, "ESP32-C3 MINI", ["aquisição por GPIO", "filtros e calibração", "buffer local", "máquina de estados"], "#E8F5EE", "#2E8B57")
    box(6.4, 4.65, 2.5, 1.45, "LÓGICA DO MVP", ["nível e balanço hídrico", "tendência de consumo", "anomalias por regras"], "#F0ECFA", "#7357A3")
    box(6.4, 2.65, 2.5, 1.35, "SEGURANÇA", ["bloqueio a seco", "histerese", "modo seguro em falha"], "#FDECEC", "#C94C4C")
    box(9.45, 4.55, 2.05, 1.55, "INTERFACE", ["servidor web local", "dashboard responsivo", "configuração"], "#EAF4F8")
    box(9.45, 2.45, 2.05, 1.45, "ATUAÇÃO", ["relé/MOSFET", "bomba/solenoide", "buzzer + LED"], "#FFF5E8", "#D9872C")
    box(12.0, 3.45, 1.6, 1.6, "USUÁRIO", ["alertas", "histórico", "comando manual"], "#F5F8FA", "#52606D")
    arrow(2.75,5.6,3.35,5.25,"sinais"); arrow(2.75,3.3,3.35,4.2,"5 V")
    arrow(5.85,5.05,6.4,5.35,"dados"); arrow(5.85,4.2,6.4,3.35,"estado")
    arrow(8.9,5.35,9.45,5.35,"métricas"); arrow(8.9,3.3,9.45,3.15,"GPIO")
    arrow(11.5,5.3,12.0,4.55,"Wi-Fi"); arrow(12.0,3.85,11.5,3.35,"comando")
    ax.text(7, 6.7, "Arquitetura conceitual consolidada", ha="center", fontsize=16, weight="bold", color="#12304A")
    ax.text(7, .35, "Fluxo: problema → requisitos → arquitetura → protótipo → teste → validação", ha="center", fontsize=9, color="#52606D")
    plt.tight_layout(); fig.savefig(path, dpi=190, bbox_inches="tight"); plt.close(fig)


def save_electrical(path: Path) -> None:
    fig, ax = plt.subplots(figsize=(14, 8))
    ax.set_xlim(0, 14); ax.set_ylim(0, 9); ax.axis("off")
    fig.patch.set_facecolor("white")
    from matplotlib.patches import FancyBboxPatch

    def comp(x,y,w,h,title, pins, color="#EAF4F8"):
        ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle="round,pad=.04,rounding_size=.1",fc=color,ec="#1976A3",lw=1.5))
        ax.text(x+w/2,y+h-.25,title,ha="center",va="top",weight="bold",fontsize=10,color="#12304A")
        ax.text(x+.18,y+h-.62,"\n".join(pins),ha="left",va="top",fontsize=8,color="#273746",family="monospace")
    def wire(points, color, label=None, dash=False):
        xs,ys=zip(*points); ax.plot(xs,ys,color=color,lw=1.7,ls="--" if dash else "-")
        if label: ax.text((xs[0]+xs[-1])/2,(ys[0]+ys[-1])/2+.12,label,ha="center",fontsize=7.5,color=color,backgroundcolor="white")

    ax.text(7,8.65,"Esquemático elétrico funcional - ESP32-C3 DevKitM-1",ha="center",fontsize=16,weight="bold",color="#12304A")
    comp(.4,6.0,2.1,1.45,"FONTE 5 V / 2 A",["+5V protegido","GND comum"],"#FFF5E8")
    comp(4.8,4.0,3.1,3.45,"ESP32-C3 DEVKITM-1",["5V / GND","GPIO0  ← ECHO (divisor)","GPIO1  → TRIG","GPIO3  ← VAZÃO ENTRADA","GPIO4  ← VAZÃO SAÍDA","GPIO5  ↔ DHT22","GPIO6  → RELÉ","GPIO7  → BUZZER/LED"],"#E8F5EE")
    comp(.4,3.85,2.6,1.55,"JSN-SR04T (5 V)",["VCC | TRIG | ECHO | GND","ECHO → 10k/20k → 3,3 V"],"#EAF4F8")
    comp(.4,1.8,2.6,1.45,"2 × YF-S201",["VCC 5 V | GND","OUT coletor → pull-up 3,3 V"],"#EAF4F8")
    comp(4.9,.75,2.9,1.35,"DHT22",["VCC 3,3 V | DATA | GND","pull-up DATA 10 kΩ"],"#EAF4F8")
    comp(9.6,5.3,3.6,1.65,"DRIVER ISOLADO",["GPIO6 → 1 kΩ → transistor/optorrelé","diodo flyback na bobina","contatos COM/NO separados"],"#FFF5E8")
    comp(10.0,2.7,2.8,1.3,"BOMBA / SOLENOIDE",["fonte própria","fusível dimensionado"],"#FDECEC")
    comp(9.8,.75,3.2,1.35,"SINALIZAÇÃO",["GPIO7 → 330 Ω → LED","buzzer via transistor"],"#F5F8FA")

    wire([(2.5,6.85),(4.8,6.85)],"#D64545","5 V")
    wire([(2.5,6.35),(4.8,6.35)],"#333333","GND")
    wire([(2.5,6.85),(3.4,6.85),(3.4,5.0),(3.0,5.0)],"#D64545")
    wire([(3.0,4.35),(3.7,4.35),(3.7,5.25),(4.8,5.25)],"#1976A3","TRIG/ECHO")
    wire([(3.0,2.55),(4.0,2.55),(4.0,4.7),(4.8,4.7)],"#1976A3","pulsos")
    wire([(6.35,2.1),(6.35,4.0)],"#1976A3","DATA")
    wire([(7.9,5.4),(9.6,5.4)],"#1976A3","GPIO6")
    wire([(11.4,5.3),(11.4,4.0)],"#C94C4C","contato seco")
    wire([(7.9,4.75),(9.1,4.75),(9.1,1.4),(9.8,1.4)],"#1976A3","GPIO7")
    ax.text(.5,.35,"Notas de segurança: nunca aplicar 5 V diretamente aos GPIO; separar potência da bomba da lógica; usar caixa IP54 ou superior, prensa-cabos, fusível e teste sem água antes da instalação.",fontsize=8.5,color="#52606D")
    plt.tight_layout(); fig.savefig(path,dpi=200,bbox_inches="tight"); plt.close(fig)


def save_simulation(path: Path) -> None:
    rng = np.random.default_rng(42)
    t = np.arange(0, 24, 1/12)  # 5 min
    demand = 0.9 + 0.25*np.sin((t-6)*2*np.pi/24)
    demand += 5.0*np.exp(-((t-7.4)/.75)**2) + 4.0*np.exp(-((t-19.2)/1.0)**2)
    demand += rng.normal(0,.18,len(t)); demand=np.clip(demand,0,None)  # L/min
    inflow = np.zeros_like(t); inflow[(t>=5.5)&(t<6.3)] = 9.5; inflow[(t>=16)&(t<16.55)] = 9.5
    level=np.zeros_like(t); level[0]=760
    for i in range(1,len(t)):
        level[i]=np.clip(level[i-1]+(inflow[i-1]-demand[i-1])*5,0,1250)
    # Falha simulada de vazamento de 14:00 a 15:00
    leak=(t>=14)&(t<15); out_meas=demand.copy(); out_meas[leak]+=3.2
    predicted=np.full_like(t,np.nan)
    for i in range(12,len(t)):
        avg=max(np.mean(out_meas[i-12:i]-inflow[i-12:i]),.05)
        predicted[i]=level[i]/avg/60
    low=level<250; anomaly=(out_meas-demand)>2.0

    fig, axs=plt.subplots(3,1,figsize=(13,9),sharex=True,gridspec_kw={'height_ratios':[1.3,1,1]})
    fig.suptitle("Simulação computacional do MVP - reservatório de 1.250 L",fontsize=16,weight="bold",color="#12304A")
    axs[0].plot(t,level,color="#1976A3",lw=2.2,label="volume estimado")
    axs[0].axhspan(0,250,color="#C94C4C",alpha=.12,label="zona crítica")
    axs[0].set_ylabel("Volume (L)"); axs[0].legend(loc="best",ncol=2); axs[0].grid(alpha=.25)
    axs[1].plot(t,inflow,label="entrada",color="#2E8B57",lw=1.8)
    axs[1].plot(t,out_meas,label="saída medida",color="#F4A261",lw=1.8)
    axs[1].fill_between(t,0,out_meas,where=anomaly,color="#C94C4C",alpha=.25,label="anomalia simulada")
    axs[1].set_ylabel("Vazão (L/min)"); axs[1].legend(loc="upper right",ncol=3); axs[1].grid(alpha=.25)
    axs[2].plot(t,predicted,color="#7357A3",lw=2,label="autonomia prevista")
    axs[2].scatter(t[anomaly],np.zeros(np.sum(anomaly))+.3,color="#C94C4C",s=12,label="alerta de vazamento")
    axs[2].set_ylabel("Autonomia (h)"); axs[2].set_xlabel("Hora do dia"); axs[2].set_xlim(0,24); axs[2].set_xticks(np.arange(0,25,2)); axs[2].grid(alpha=.25); axs[2].legend(loc="upper right")
    fig.text(.5,.015,"Modelo: balanço de volume a cada 5 min; consumo sintético; regra de anomalia > 2 L/min acima da linha de base. Não substitui ensaio físico.",ha="center",fontsize=8,color="#52606D")
    plt.tight_layout(rect=[0,.04,1,.95]); fig.savefig(path,dpi=190,bbox_inches="tight"); plt.close(fig)


def save_tank_render(path: Path) -> None:
    mesh_path=ROOT/"3d"/"water_tank"/"ibc+water+tank+1250l.obj"
    mesh=trimesh.load(mesh_path,force="mesh",process=False)
    verts=np.asarray(mesh.vertices); faces=np.asarray(mesh.faces)
    # amostra para renderização leve
    if len(faces)>18000: faces=faces[np.linspace(0,len(faces)-1,18000,dtype=int)]
    fig=plt.figure(figsize=(8,6)); ax=fig.add_subplot(111,projection="3d")
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    poly=Poly3DCollection(verts[faces],facecolor="#D9EEF5",edgecolor="#5C7485",linewidth=.08,alpha=.95)
    ax.add_collection3d(poly)
    mins,maxs=verts.min(0),verts.max(0); center=(mins+maxs)/2; span=max(maxs-mins)/2
    ax.set_xlim(center[0]-span,center[0]+span); ax.set_ylim(center[1]-span,center[1]+span); ax.set_zlim(center[2]-span,center[2]+span)
    ax.view_init(elev=22,azim=35); ax.set_axis_off(); ax.set_title("Modelo 3D de referência - reservatório IBC 1.250 L",color="#12304A",weight="bold",pad=8)
    plt.tight_layout(); fig.savefig(path,dpi=180,bbox_inches="tight",transparent=False); plt.close(fig)


def styles():
    s=getSampleStyleSheet()
    s.add(ParagraphStyle(name="BodyDV",parent=s["BodyText"],fontName="DejaVu",fontSize=9.2,leading=13,textColor=colors.HexColor("#273746"),spaceAfter=7))
    s.add(ParagraphStyle(name="SmallDV",parent=s["BodyText"],fontName="DejaVu",fontSize=7.4,leading=9.5,textColor=GRAY))
    s.add(ParagraphStyle(name="H1DV",parent=s["Heading1"],fontName="DejaVu-Bold",fontSize=19,leading=22,textColor=NAVY,spaceBefore=5,spaceAfter=10))
    s.add(ParagraphStyle(name="H2DV",parent=s["Heading2"],fontName="DejaVu-Bold",fontSize=12.5,leading=15,textColor=BLUE,spaceBefore=8,spaceAfter=5))
    s.add(ParagraphStyle(name="H3DV",parent=s["Heading3"],fontName="DejaVu-Bold",fontSize=10,leading=12,textColor=NAVY,spaceBefore=6,spaceAfter=3))
    s.add(ParagraphStyle(name="CoverTitle",fontName="DejaVu-Bold",fontSize=27,leading=31,textColor=colors.white,alignment=TA_LEFT))
    s.add(ParagraphStyle(name="CoverSub",fontName="DejaVu",fontSize=12,leading=17,textColor=colors.HexColor("#DCEEF5")))
    return s


S=styles(); B=S["BodyDV"]; SM=S["SmallDV"]; H1=S["H1DV"]; H2=S["H2DV"]; H3=S["H3DV"]

def P(text, style=B): return Paragraph(text,style)

def bullet(text): return P("• "+text,B)

def tbl(rows,widths=None,header=True,font=7.7):
    data=[[P(str(c), ParagraphStyle(name=f"cell{font}{i}",fontName="DejaVu-Bold" if header and r==0 else "DejaVu",fontSize=font,leading=font+2,textColor=colors.white if header and r==0 else colors.HexColor("#273746"))) for i,c in enumerate(row)] for r,row in enumerate(rows)]
    t=Table(data,colWidths=widths,repeatRows=1 if header else 0,hAlign="LEFT")
    ts=[("VALIGN",(0,0),(-1,-1),"TOP"),("GRID",(0,0),(-1,-1),.35,colors.HexColor("#B8C7D1")),("LEFTPADDING",(0,0),(-1,-1),5),("RIGHTPADDING",(0,0),(-1,-1),5),("TOPPADDING",(0,0),(-1,-1),4),("BOTTOMPADDING",(0,0),(-1,-1),4)]
    if header: ts += [("BACKGROUND",(0,0),(-1,0),NAVY)]
    for r in range(1 if header else 0,len(rows)):
        if r%2==0: ts.append(("BACKGROUND",(0,r),(-1,r),PALE))
    t.setStyle(TableStyle(ts)); return t


def page_header_footer(canvas, doc):
    canvas.saveState(); w,h=A4
    canvas.setFillColor(NAVY); canvas.rect(0,h-1.05*cm,w,1.05*cm,fill=1,stroke=0)
    canvas.setFont("DejaVu-Bold",8); canvas.setFillColor(colors.white)
    canvas.drawString(1.5*cm,h-.68*cm,"SIMAQUA | Documentação técnica do protótipo")
    canvas.setFillColor(colors.HexColor("#DCEEF5")); canvas.drawRightString(w-1.5*cm,h-.68*cm,"IFPB • Técnicas de Prototipagem")
    canvas.setStrokeColor(colors.HexColor("#CAD8E0")); canvas.line(1.5*cm,.95*cm,w-1.5*cm,.95*cm)
    canvas.setFont("DejaVu",7.5); canvas.setFillColor(GRAY); canvas.drawString(1.5*cm,.55*cm,"Versão 1.0 • 23/11/2026")
    canvas.drawRightString(w-1.5*cm,.55*cm,f"Página {doc.page}")
    canvas.restoreState()


def cover(canvas, doc):
    canvas.saveState(); w,h=A4
    canvas.setFillColor(NAVY); canvas.rect(0,0,w,h,fill=1,stroke=0)
    canvas.setFillColor(BLUE); canvas.circle(w*0.85,h*0.82,3.6*cm,fill=1,stroke=0)
    canvas.setFillColor(CYAN); canvas.circle(w*0.88,h*0.78,2.2*cm,fill=1,stroke=0)
    canvas.setFillColor(colors.white); canvas.setFont("DejaVu-Bold",11); canvas.drawString(1.6*cm,h-2.0*cm,"INSTITUTO FEDERAL DA PARAÍBA - IFPB")
    canvas.setFont("DejaVu",9); canvas.setFillColor(colors.HexColor("#DCEEF5")); canvas.drawString(1.6*cm,h-2.55*cm,"Disciplina de Técnicas de Prototipagem")
    canvas.setFont("DejaVu-Bold",30); canvas.setFillColor(colors.white); canvas.drawString(1.6*cm,h-7.1*cm,"SIMAQUA")
    canvas.setFont("DejaVu-Bold",17); canvas.drawString(1.6*cm,h-8.25*cm,"Monitoramento inteligente de reservatórios")
    canvas.setFont("DejaVu",11); canvas.setFillColor(colors.HexColor("#DCEEF5"));
    text=canvas.beginText(1.6*cm,h-9.3*cm); text.setLeading(16)
    for line in ["Documento de requisitos e projeto conceitual", "Imagens 3D • esquemático elétrico • simulação computacional"]: text.textLine(line)
    canvas.drawText(text)
    canvas.setFillColor(colors.HexColor("#173E5D")); canvas.roundRect(1.6*cm,2.2*cm,w-3.2*cm,4.0*cm,.25*cm,fill=1,stroke=0)
    canvas.setFillColor(colors.white); canvas.setFont("DejaVu-Bold",9); canvas.drawString(2.0*cm,5.35*cm,"EQUIPE")
    canvas.setFont("DejaVu",10); canvas.drawString(2.0*cm,4.75*cm,"Marcos Vinicius Belo da Silva • Jefferson Amorim")
    canvas.setFont("DejaVu-Bold",9); canvas.drawString(2.0*cm,3.95*cm,"VERSÃO E DATA")
    canvas.setFont("DejaVu",10); canvas.drawString(2.0*cm,3.35*cm,"Versão 1.0 • 23 de novembro de 2026")
    canvas.restoreState()


def build_pdf(path: Path, arch: Path, elec: Path, sim: Path, tank: Path) -> None:
    doc=BaseDocTemplate(str(path),pagesize=A4,rightMargin=1.5*cm,leftMargin=1.5*cm,topMargin=1.45*cm,bottomMargin=1.25*cm,title="SIMAQUA - Documento de requisitos e projeto conceitual",author="Marcos Vinicius Belo da Silva; Jefferson Amorim")
    cover_frame=Frame(doc.leftMargin,doc.bottomMargin,doc.width,doc.height,id="cover_body")
    main_frame=Frame(doc.leftMargin,doc.bottomMargin,doc.width,doc.height,id="main_body")
    doc.addPageTemplates([PageTemplate(id="cover",frames=[cover_frame],onPage=cover),PageTemplate(id="main",frames=[main_frame],onPage=page_header_footer)])
    story=[Spacer(1,24.5*cm),NextPageTemplate("main"),PageBreak()]

    story += [P("Resumo executivo",H1),P("O SIMAQUA é um protótipo embarcado para monitorar um reservatório de água, estimar sua autonomia, detectar consumo anômalo e proteger a bomba contra acionamento a seco. A proposta usa um ESP32-C3, sensores de nível, vazão de entrada e saída e condições ambientais. O MVP processa dados localmente, apresenta um dashboard via Wi-Fi e mantém as funções críticas mesmo sem conexão externa."),
              P("Status da entrega",H2),tbl([["Item obrigatório","Evidência nesta entrega","Status"],["Documento de requisitos","Seções 1 a 8, requisitos rastreáveis RF/RNF","Atendido"],["Projeto conceitual","Arquitetura, interfaces e modelo operacional","Atendido"],["Imagens 3D","Reservatório IBC e placa ESP32-C3","Atendido"],["Esquemático elétrico","Pinagem, condicionamento e segurança","Atendido"],["Simulações","Cenário computacional de 24 h e plano de testes","Atendido"],["Vídeo demonstrativo","Bônus, condicionado à montagem física","Não aplicável nesta versão"]],[5.1*cm,8.7*cm,3.2*cm]),
              P("Decisões de correção",H2),bullet("A placa foi padronizada como ESP32-C3 DevKitM-1, coerente com o arquivo 3D disponível."),bullet("A previsão do MVP usa tendência de consumo e regras determinísticas; aprendizado de máquina foi movido para evolução futura."),bullet("O orçamento considera materiais do protótipo, sem salários acadêmicos fictícios."),bullet("O cronograma foi reduzido para oito semanas, compatível com um MVP de disciplina."),PageBreak()]

    story += [P("1. Identificação e descrição da solução",H1),tbl([["Campo","Conteúdo"],["Nome / sigla","Sistema Inteligente de Monitoramento de Água - SIMAQUA"],["Equipe","Marcos Vinicius Belo da Silva; Jefferson Amorim"],["Disciplina","Técnicas de Prototipagem - IFPB"],["Versão","1.0"],["Data","23/11/2026"],["Reservatório de referência","IBC de 1.250 L, formato regular e conhecido"]],[4.5*cm,12.5*cm]),
              P("Descrição da ideia",H2),P("O projeto desenvolverá um módulo instalado junto a caixas d'água ou cisternas para transformar medições isoladas em informação operacional. O sistema observará o nível disponível, a vazão que entra, a vazão consumida e as condições ambientais do compartimento eletrônico."),P("O ESP32-C3 executará localmente o cálculo de volume, o balanço hídrico e regras de segurança. Um painel web mostrará nível, vazões, consumo acumulado, autonomia estimada e histórico de alertas. A conexão Wi-Fi melhora a experiência, mas não será necessária para a proteção local da bomba."),P("O diferencial da proposta é combinar monitoramento e proteção em uma arquitetura de baixo custo, com decisões auditáveis e sem depender de nuvem no MVP. O desenho também prevê calibração para reservatórios de geometrias diferentes."),
              P("Contexto e justificativa",H2),P("A irregularidade do abastecimento pode esvaziar reservatórios sem aviso, interromper atividades domésticas e levar ao acionamento indevido de bombas. Soluções simples de boia indicam estados discretos e não fornecem histórico, tendência de consumo ou diagnóstico de vazamentos. O protótipo busca oferecer visibilidade contínua e uma camada adicional de segurança, mantendo limites claros: não é instrumento de faturamento nem sistema certificado para controle industrial."),PageBreak()]

    story += [P("2. Problema, público e objetivos",H1),P("<b>Problema:</b> usuários de reservatórios residenciais ou de pequenos estabelecimentos não dispõem de uma forma acessível de saber quanto volume resta, por quanto tempo ele será suficiente e se há consumo anômalo, o que favorece falta inesperada de água e operação insegura da bomba."),
              P("Público-alvo e partes interessadas",H2),tbl([["Grupo","Necessidade / interesse"],["Moradores e proprietários","Consultar nível e autonomia; receber alertas claros."],["Síndicos e responsáveis por manutenção","Identificar desperdício, falhas e histórico de eventos."],["Equipe do projeto","Construir, calibrar, testar e documentar o protótipo."],["Professor / avaliador","Verificar coerência entre problema, requisitos, arquitetura e evidências."],["Fornecedores de componentes","Disponibilidade e especificação dos sensores e atuadores."]],[5.4*cm,11.6*cm]),
              P("Objetivo geral",H2),P("Construir e validar um protótipo embarcado capaz de monitorar um reservatório, estimar a autonomia e acionar mecanismos de alerta e proteção com processamento local."),
              P("Objetivos específicos e métricas",H2),tbl([["ID","Objetivo","Critério de sucesso"],["OE-01","Medir o nível sem contato com a água.","Erro médio ≤ 3 cm após calibração no tanque de teste."],["OE-02","Medir entrada e saída de água.","Erro relativo ≤ 10% entre 2 e 20 L/min no ensaio acadêmico."],["OE-03","Evitar acionamento a seco.","Bloqueio em até 2 s após confirmação do nível crítico."],["OE-04","Exibir situação operacional.","Dashboard atualiza em até 5 s na rede local."],["OE-05","Registrar eventos relevantes.","Manter pelo menos 7 dias de totais e 100 eventos locais."]],[1.5*cm,8.0*cm,7.5*cm]),PageBreak()]

    req_rows=[["ID","Requisito funcional","Prior.","Verificação"],
      ["RF-01","Medir distância até a superfície e converter em nível/volume pela geometria calibrada.","Alta","Teste TC-01"],
      ["RF-02","Medir vazão de entrada e de saída por pulsos e acumular litros.","Alta","TC-02"],
      ["RF-03","Exibir nível, volume, vazões, consumo e estado da bomba no dashboard local.","Alta","TC-05"],
      ["RF-04","Calcular autonomia pela média móvel do consumo líquido.","Média","TC-03"],
      ["RF-05","Detectar vazamento provável por vazão persistente fora do perfil configurado.","Alta","TC-04"],
      ["RF-06","Bloquear a bomba em nível crítico ou falha válida do sensor de nível.","Alta","TC-06"],
      ["RF-07","Permitir comando manual somente quando as travas de segurança estiverem satisfeitas.","Alta","TC-06"],
      ["RF-08","Armazenar configuração, totais e eventos; recuperar após reinicialização.","Média","TC-07"],
      ["RF-09","Sinalizar localmente alerta por LED/buzzer.","Média","Inspeção"],
      ["RF-10","Permitir calibração de altura útil, volume e fator de pulsos.","Alta","TC-01/02"]]
    story += [P("3. Requisitos",H1),P("Os requisitos foram reescritos para serem testáveis e rastreáveis. Prioridade alta define o MVP obrigatório; média pode ser simplificada sem comprometer a segurança."),tbl(req_rows,[1.35*cm,9.4*cm,1.5*cm,4.75*cm],font=7.2),Spacer(1,8),
              tbl([["ID","Requisito não funcional","Meta"],["RNF-01","Tempo de resposta da proteção","≤ 2 s após leitura confirmada"],["RNF-02","Periodicidade do nível","10 s, configurável"],["RNF-03","Disponibilidade local","Operação contínua por 24 h no ensaio"],["RNF-04","Tolerância a falhas","Leitura inválida não pode travar o firmware"],["RNF-05","Segurança elétrica","GPIO em 3,3 V; isolamento da carga; fusível e caixa protegida"],["RNF-06","Usabilidade","Dashboard responsivo com estados por texto e cor"],["RNF-07","Privacidade","Sem envio de dados para nuvem no MVP"],["RNF-08","Manutenibilidade","Pinagem e parâmetros centralizados e documentados"]],[1.5*cm,9.8*cm,5.7*cm],font=7.4),PageBreak()]

    story += [P("4. Escopo do protótipo",H1),tbl([["Incluído no MVP","Fora do escopo desta entrega"],["Medição de nível por ultrassom","Certificação metrológica ou sanitária"],["Medição de vazão de entrada e saída","Integração com concessionária de água"],["DHT22 para diagnóstico ambiental","Aplicativo móvel nativo"],["Dashboard web local","Armazenamento em nuvem"],["Previsão por tendência e alertas por regras","Modelo de ML treinado com dados reais"],["Proteção lógica da bomba e comando manual seguro","Comutação direta de bomba de alta potência sem painel adequado"],["Registro local de totais e eventos","Produto comercial acabado"]],[8.5*cm,8.5*cm]),
              P("Premissas",H2),bullet("O reservatório possui geometria conhecida; a calibração converte distância em volume."),bullet("Há fonte 5 V estabilizada e instalação protegida de respingos e condensação."),bullet("A bomba usa circuito de potência próprio; o protótipo comanda apenas relé/contator dimensionado."),bullet("Os ensaios de bancada serão realizados antes de qualquer teste próximo à água."),
              P("Restrições",H2),bullet("Utilizar ao menos três tipos de sensores: nível, vazão e temperatura/umidade."),bullet("Processamento crítico local no ESP32-C3."),bullet("Orçamento de materiais do protótipo limitado a R$ 500,00."),bullet("Conclusão do MVP em oito semanas acadêmicas."),PageBreak(),
              P("5. Arquitetura conceitual",H1),Image(str(arch),width=17.5*cm,height=8.1*cm),P("O caminho crítico é deliberadamente local: sensores → aquisição → regras de segurança → driver. Interface e Wi-Fi são consumidores do estado, não pré-requisitos para proteção. Uma falha de conexão mantém a leitura e o bloqueio funcionando."),
              P("Estados principais",H2),tbl([["Estado","Condição","Saída segura"],["NORMAL","Sensores válidos; nível acima do mínimo","Medição e comandos permitidos"],["NÍVEL BAIXO","Volume abaixo do limite com histerese","Bloqueia bomba e alerta"],["SENSOR INVÁLIDO","Falhas consecutivas ou valor impossível","Bloqueia bomba; mantém último valor marcado como inválido"],["VAZAMENTO PROVÁVEL","Saída persistente acima do limite sem uso esperado","Alerta; não fecha tubulação automaticamente"],["SEM REDE","Wi-Fi indisponível","Continua localmente e tenta reconectar"]],[4.1*cm,7.8*cm,5.1*cm]),PageBreak()]

    story += [P("6. Componentes, interfaces e esquemático",H1),tbl([["Componente","Função","Faixa / observação"],["ESP32-C3 DevKitM-1","Controle, Wi-Fi e dashboard","GPIO de 3,3 V; evitar pinos de strapping no projeto final"],["JSN-SR04T","Distância até a água","5 V; faixa típica 25 cm a 4,5 m; ECHO deve ser reduzido"],["2 × YF-S201","Vazão de entrada e saída","1 a 30 L/min; aproximadamente 450 pulsos/L"],["DHT22","Temperatura e umidade do compartimento","Diagnóstico ambiental; não mede água"],["Módulo relé/driver","Interface com bomba ou solenoide","Preferir optoisolado; carga em fonte separada"],["Fonte 5 V / 2 A","Alimentação da lógica e sensores","Protegida por fusível; margem para picos"],["Caixa e prensa-cabos","Proteção mecânica","Meta IP54 ou superior no protótipo"]],[4.3*cm,7.1*cm,5.6*cm],font=7.2),Spacer(1,8),Image(str(elec),width=17.4*cm,height=9.8*cm),PageBreak(),
              P("Mapa de pinos proposto",H2),tbl([["Sinal","GPIO","Condicionamento"],["JSN TRIG","GPIO1","Saída 3,3 V; validar versão do módulo"],["JSN ECHO","GPIO0","Divisor resistivo 10 kΩ / 20 kΩ para ≤ 3,3 V"],["YF entrada","GPIO3","Pull-up de 10 kΩ para 3,3 V; interrupção"],["YF saída","GPIO4","Pull-up de 10 kΩ para 3,3 V; interrupção"],["DHT22 DATA","GPIO5","Pull-up de 10 kΩ para 3,3 V"],["Relé/driver","GPIO6","Transistor ou módulo compatível com 3,3 V"],["LED/buzzer","GPIO7","Resistor/transistor conforme a carga"]],[4.1*cm,3.2*cm,9.7*cm]),
              P("Critérios de integração elétrica",H2),bullet("Compartilhar GND apenas no lado de baixa tensão e manter a carga da bomba fisicamente separada."),bullet("Não conectar ECHO ou saída de sensor em 5 V diretamente ao ESP32-C3."),bullet("Usar diodo de roda livre em bobinas DC e módulo apropriado para cargas AC."),bullet("Validar cada sensor individualmente antes da montagem conjunta."),PageBreak()]

    esp_img=ROOT/"3d"/"esp32-c3-mini-devkit-1.snapshot.4"/"esp32-c3-mini-devkit.PNG"
    story += [P("7. Projeto físico e imagens 3D",H1),P("Os modelos disponíveis representam a placa de controle e um reservatório IBC de referência. Eles orientam volume ocupado e contexto de instalação; a caixa eletrônica definitiva ainda deve ser modelada após a medição dos conectores, prensa-cabos e módulo de relé."),
              Table([[Image(str(tank),width=8.2*cm,height=6.1*cm),Image(str(esp_img),width=8.2*cm,height=6.1*cm)]],colWidths=[8.5*cm,8.5*cm],style=TableStyle([("VALIGN",(0,0),(-1,-1),"MIDDLE"),("BOX",(0,0),(-1,-1),.4,colors.HexColor("#B8C7D1")),("INNERGRID",(0,0),(-1,-1),.4,colors.HexColor("#B8C7D1")),("LEFTPADDING",(0,0),(-1,-1),5),("RIGHTPADDING",(0,0),(-1,-1),5)])),Spacer(1,6),
              tbl([["Diretriz mecânica","Aplicação"],["Caixa fora da zona de respingo","Fixação lateral ou superior, com acesso para manutenção"],["Sensor ultrassônico perpendicular à lâmina","Evitar parede, boia e obstáculos no cone de medição"],["Prensa-cabos e laço de gotejamento","Impedir que água percorra o cabo até a caixa"],["Separação lógica/potência","Relé e bornes de carga afastados do ESP32 e sensores"],["Ventilação controlada","Reduzir condensação sem expor a eletrônica"]],[6.1*cm,10.9*cm]),PageBreak()]

    story += [P("8. Simulação e critérios de validação",H1),Image(str(sim),width=17.4*cm,height=12.0*cm),P("A simulação reproduz um dia com dois períodos de reposição, picos de consumo e uma fuga artificial entre 14 h e 15 h. Ela verifica a coerência dos cálculos e das regras antes da montagem, mas não comprova precisão de sensores nem segurança elétrica."),
              P("Resultados esperados",H2),bullet("O volume permanece limitado entre 0 e 1.250 L."),bullet("A autonomia cai com consumo líquido e aumenta após reposição."),bullet("A fuga de 3,2 L/min acima da linha de base produz alerta persistente."),bullet("O nível crítico aciona a trava somente após confirmação e histerese."),PageBreak(),
              P("Plano de testes e rastreabilidade",H1),tbl([["Caso","Procedimento","Requisitos","Aceite"],["TC-01 Nível","Comparar 5 alturas conhecidas com régua.","RF-01, RF-10","Erro médio ≤ 3 cm"],["TC-02 Vazão","Coletar volume conhecido e comparar pulsos.","RF-02, RF-10","Erro ≤ 10%"],["TC-03 Autonomia","Injetar série sintética de consumo constante.","RF-04","Erro de cálculo ≤ 5%"],["TC-04 Anomalia","Manter vazão acima do limite por tempo configurado.","RF-05","Alerta no prazo definido"],["TC-05 Interface","Abrir dashboard em celular e notebook.","RF-03, RNF-06","Atualização ≤ 5 s"],["TC-06 Segurança","Simular nível baixo, sensor inválido e comando manual.","RF-06, RF-07","Bomba nunca energiza em condição insegura"],["TC-07 Retenção","Reiniciar após gerar totais e eventos.","RF-08","Dados reaparecem íntegros"],["TC-08 Estabilidade","Operar por 24 h com sinais simulados.","RNF-03, RNF-04","Sem travamento; recuperação automática"]],[1.6*cm,6.0*cm,4.2*cm,5.2*cm],font=7.0),
              P("Registro de evidência",H2),P("Para cada caso, registrar data, versão do firmware, montagem, valores esperados/medidos, foto ou captura, resultado e responsável. Somente testes executados devem ser marcados como aprovados; nesta versão, os casos permanecem planejados."),PageBreak()]

    story += [P("9. Orçamento, cronograma e responsabilidades",H1),P("Valores são estimativas acadêmicas de novembro de 2026 e devem ser substituídos por cotações antes da compra."),tbl([["Item","Qtd.","Estimativa unitária","Subtotal"],["ESP32-C3 DevKitM-1","1","R$ 55,00","R$ 55,00"],["JSN-SR04T","1","R$ 45,00","R$ 45,00"],["YF-S201","2","R$ 35,00","R$ 70,00"],["DHT22","1","R$ 25,00","R$ 25,00"],["Relé/driver + proteção","1","R$ 35,00","R$ 35,00"],["Fonte 5 V / 2 A","1","R$ 35,00","R$ 35,00"],["Caixa, prensa-cabos e fixação","1","R$ 70,00","R$ 70,00"],["Cabos, resistores, placa e conectores","1 lote","R$ 50,00","R$ 50,00"],["Reserva técnica (10%)","-","-","R$ 38,50"],["TOTAL ESTIMADO","","","R$ 423,50"]],[6.3*cm,2.0*cm,4.0*cm,4.7*cm]),
              P("Cronograma de oito semanas",H2),tbl([["Semana","Entregas"],["1","Fechar requisitos, pinagem e lista de materiais"],["2","Montar e testar alimentação e sensores individualmente"],["3","Integrar aquisição, filtros e calibração"],["4","Implementar estados, travas e acionamento seguro"],["5","Criar armazenamento local e dashboard"],["6","Montar caixa/estrutura e executar testes de bancada"],["7","Executar TC-01 a TC-08 e corrigir falhas"],["8","Consolidar documentação e, se houver montagem física, gravar vídeo bônus"]],[2.5*cm,14.5*cm]),PageBreak(),
              P("Responsabilidades",H2),tbl([["Papel","Responsabilidade principal","Evidência"],["Coordenação / requisitos","Escopo, cronograma, rastreabilidade e relatório","Documento e atas"],["Hardware / firmware","Montagem, drivers, aquisição e segurança","Esquemático, código e testes"],["Interface / dados","Dashboard, armazenamento e cálculos","Capturas e testes TC-03/05/07"],["Modelagem 3D / validação","Caixa, instalação, ensaios e vídeo bônus","Arquivos 3D, fotos e registros"]],[4.0*cm,8.0*cm,5.0*cm]),
              P("Observação",H3),P("Os nomes devem ser associados aos papéis pela equipe antes da submissão caso a divisão real seja diferente. O documento evita atribuir experiência ou execução que ainda não foi evidenciada."),PageBreak()]

    story += [P("10. Riscos e plano de resposta",H1),tbl([["Risco","Prob.","Impacto","Resposta"],["Condensação ou eco falso","Média","Alto","Filtro mediano, validação temporal e reposicionamento"],["5 V em GPIO do ESP32","Média","Alto","Divisor/pull-up a 3,3 V e teste com multímetro"],["Relé inadequado para a bomba","Média","Alto","Usar contator/driver dimensionado e separar potência"],["Sensor de vazão fora da faixa","Média","Médio","Calibração por volume e declarar faixa útil"],["Perda de Wi-Fi","Alta","Baixo","Operação local e reconexão automática"],["Escopo excessivo com ML","Alta","Médio","MVP determinístico; ML apenas após base de dados"],["Atraso de componentes","Média","Médio","Substitutos compatíveis e sinais simulados"],["Infiltração na caixa","Baixa","Alto","Caixa protegida, prensa-cabos e inspeção"]],[6.0*cm,2.0*cm,2.0*cm,7.0*cm],font=7.2),
              P("Critérios de encerramento do MVP",H2),bullet("Todos os requisitos de prioridade alta têm caso de teste executado e evidência anexada."),bullet("Nenhuma falha conhecida permite ligar a bomba com nível crítico ou sensor inválido."),bullet("O custo real e a pinagem final foram atualizados no documento."),bullet("O protótipo opera por 24 h em bancada sem travamento não recuperável."),
              P("Conclusão",H2),P("A proposta consolidada transforma o material inicial em um projeto verificável. A arquitetura preserva a ambição de gestão inteligente de água, mas estabelece um MVP coerente com tempo, orçamento e evidências disponíveis. O próximo marco é a montagem de bancada e a execução formal dos casos de teste."),PageBreak(),
              P("Referências técnicas",H1),P("[1] Espressif Systems. <i>ESP32-C3-DevKitM-1 User Guide</i>. Documentação oficial, acesso em 23/11/2026. https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32c3/esp32-c3-devkitm-1/user_guide.html"),P("[2] JSN. <i>JSN-SR04T Ultrasonic Distance Measurement Instruction Manual</i>. Especificações de alimentação, faixa e sinais."),P("[3] YF-S201. <i>Hall Effect Water Flow Sensor Datasheet</i>. Relação típica F = 7,5 × Q e cerca de 450 pulsos/L; confirmar o lote adquirido."),P("[4] Aosong. <i>AM2302/DHT22 Temperature and Humidity Sensor Datasheet</i>."),P("[5] Arquivos fornecidos pela equipe: pré-projeto em prancha, diagrama conceitual e modelos 3D do ESP32-C3 e reservatório IBC."),
              P("Controle de versão",H2),tbl([["Versão","Data","Alteração"],["1.0","23/11/2026","Consolidação dos requisitos; correção de escopo; inclusão de arquitetura, esquemático, 3D, simulação, orçamento, testes e riscos."]],[2.0*cm,3.0*cm,12.0*cm])]

    doc.build(story)


def build_checklist(path: Path):
    text="""# Checklist de submissão - SIMAQUA

## Obrigatórios

- [x] Documento de requisitos conforme o roteiro oficial.
- [x] Projeto conceitual com arquitetura e interfaces.
- [x] Imagens 3D do reservatório e da placa ESP32-C3.
- [x] Esquemático elétrico funcional e mapa de pinos.
- [x] Simulação computacional identificada como simulação.
- [x] Orçamento, cronograma, responsabilidades, riscos e plano de testes.

## Antes de enviar

- [ ] Confirmar nomes completos da equipe, curso e turma.
- [ ] Substituir estimativas por preços cotados, se exigido pelo professor.
- [ ] Confirmar a revisão exata dos sensores comprados e atualizar a pinagem.
- [ ] Executar TC-01 a TC-08 e anexar fotos/capturas; não marcar teste planejado como aprovado.
- [ ] Exportar o firmware e arquivos da caixa 3D quando forem produzidos.
- [ ] Anexar no Classroom o PDF final e, opcionalmente, os anexos separados.

## Bônus

- [ ] Se houver protótipo físico, gravar vídeo mostrando requisitos funcionais, montagem em protoboard/placa perfurada e caixa 3D.
"""
    path.write_text(text,encoding="utf-8")


def main():
    arch=ASSETS/"arquitetura_conceitual.png"; elec=ASSETS/"esquematico_eletrico.png"; sim=ASSETS/"simulacao_mvp.png"; tank=ASSETS/"reservatorio_3d.png"
    save_architecture(arch); save_electrical(elec); save_simulation(sim); save_tank_render(tank)
    build_pdf(OUT/"SIMAQUA_documentacao_final.pdf",arch,elec,sim,tank)
    build_checklist(OUT/"CHECKLIST_SUBMISSAO.md")
    print(OUT/"SIMAQUA_documentacao_final.pdf")

if __name__=="__main__": main()
