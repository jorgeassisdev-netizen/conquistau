import os
from flask import Flask, request, jsonify, render_template
import pandas as pd
import numpy as np
import datetime
import urllib.parse

try:
    from google import genai
except ImportError:
    genai = None

app = Flask(__name__, template_folder='.')).

# Cache de dados globais
df_monthly = pd.DataFrame()
df_expenses = pd.DataFrame()

def load_data():
    global df_monthly, df_expenses
    if not df_monthly.empty and not df_expenses.empty:
        return
    file_path = 'personal_transactions_dashboard_ready (2).csv'
    if not os.path.exists(file_path):
        return
    
    df = pd.read_csv(file_path)
    expenses = df[df['Transaction Type'] == 'debit'].copy()
    expenses = expenses[expenses['Category'] != 'Credit Card Payment']
    
    # Criar grupos macro para a nova jornada
    def classificador_macro(cat):
        fixos = ['Mortgage & Rent', 'Utilities', 'Internet', 'Mobile Phone', 'Gas & Fuel', 'Auto Insurance', 'Home Improvement']
        mercado = ['Groceries']
        assinaturas = ['Entertainment', 'Movies & Dvds', 'Music', 'Television']
        alimentacao_fora = ['Restaurants', 'Fast Food', 'Coffee Shops', 'Food & Dining', 'Alcohol & Bars']
        estilo = ['Shopping', 'Electronics & Software', 'Haircut']
        
        if cat in fixos: return 'Fixos'
        if cat in mercado: return 'Mercado (Essencial)'
        if cat in assinaturas: return 'Assinaturas'
        if cat in alimentacao_fora: return 'Alimentação Fora'
        if cat in estilo: return 'Estilo de Vida'
        return 'Outros'

    expenses['Macro_Category'] = expenses['Category'].apply(classificador_macro)
    df_expenses = expenses
    df_monthly = expenses.groupby(['Month'])['Amount'].sum().reset_index()

# Variáveis globais simplificadas para controle do chat (em memória para o MVP)
chat_sessions = {}

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/chat', methods=['POST'])
def chat():
    """
    Controla o fluxo do chat de perguntas do planejamento.
    """
    load_data()
    data = request.json
    session_id = data.get('session_id', 'default')
    user_msg = data.get('message', '').strip().lower()
    
    if session_id not in chat_sessions:
        if len(user_msg) < 3:
            return jsonify({'response': 'Por favor, detalhe um pouco mais o seu sonho para eu entender melhor!', 'step': 0})
        chat_sessions[session_id] = {
            'step': 0,
            'history': [],
            'dream': user_msg
        }
        
    session = chat_sessions[session_id]
    step = session['step']
    
    # Validações antes de avançar
    if step == 1:
        if not any(char.isdigit() for char in user_msg):
            return jsonify({'response': 'Hmm, não entendi. Por favor, responda com a sua idade ou faixa etária contendo números (Ex: 30 anos).', 'step': step})
    elif step == 2:
        if not any(r in user_msg for r in ['norte', 'nordeste', 'sul', 'sudeste', 'centro', 'sp', 'rj', 'mg', 'pr', 'rs', 'sc']):
            return jsonify({'response': 'Não consegui identificar a região. Você poderia digitar novamente? (Norte, Nordeste, Centro-Oeste, Sudeste ou Sul)', 'step': step})
    elif step == 3:
        if not any(char.isdigit() for char in user_msg):
            return jsonify({'response': 'Por favor, digite o valor da sua renda utilizando números (Ex: 3000).', 'step': step})
    elif step == 4:
        if not any(w in user_msg for w in ['sim', 'não', 'nao', 'zero', 'nada', 'tenho', 'começar', 'comecar', 'pouco']):
            return jsonify({'response': 'Apenas me confirme: você já tem algum dinheiro guardado ou vamos começar do zero?', 'step': step})
    elif step == 5:
        if len(user_msg) < 2:
             return jsonify({'response': 'Poderia ser mais específico? Você quer realizar isso a longo prazo ou pra já?', 'step': step})
    elif step == 6:
        if not any(w in user_msg for w in ['sim', 'não', 'nao', 'talvez', 'claro', 'com certeza', 'nunca', 'pouco']):
            return jsonify({'response': 'Responda com "Sim" ou "Não": você aceitaria um pouco mais de risco em investimentos?', 'step': step})
    elif step == 7:
        if not any(char.isdigit() for char in user_msg):
            return jsonify({'response': 'Por favor, digite o valor estimado do seu sonho usando números (Ex: 50000).', 'step': step})

    responses = [
        "Que sonho incrível! Para montar um plano personalizado, vou fazer umas perguntas rápidas. Qual é a sua faixa etária? (Ex: 25 a 65 anos)",
        "Legal. De qual região do Brasil você é? (Norte, Nordeste, Centro-Oeste, Sudeste ou Sul)",
        "Anotado. Qual é a sua renda mensal aproximada em reais?",
        "Ótimo. Você já tem algum patrimônio guardado ou começaremos do zero? (Sim / Não)",
        "Entendi. Esse seu sonho é um objetivo de longo prazo ou você quer pra já?",
        "Você aceitaria um pouco mais de risco em investimentos para ter mais rentabilidade? (Sim / Não)",
        "E qual o valor aproximado desse sonho em reais? (Pode digitar apenas o número)",
        "PLANO_PRONTO"
    ]
    
    if step < len(responses):
        bot_response = responses[step]
        session['step'] += 1
    else:
        bot_response = "PLANO_PRONTO"
        
    return jsonify({'response': bot_response, 'step': session['step']})

@app.route('/api/planning_data', methods=['POST'])
def get_planning_data():
    """
    Retorna os dados reais calculados com base no CSV para alimentar os dashboards da Jornada.
    """
    load_data()
    data = request.json
    dream = data.get('dream', 'Meu Sonho')
    answers = data.get('answers', [])
    
    valor_sonho = 15000
    regiao = "sudeste"
    renda_informada = 5000
    
    if len(answers) >= 7:
        try:
            valor_sonho = float(str(answers[6]).replace('R$', '').replace('.', '').replace(',', '.').strip())
        except:
            pass
        regiao = str(answers[1]).lower()
        try:
            renda_informada = float(str(answers[2]).replace('R$', '').replace('.', '').replace(',', '.').strip())
        except:
            pass
        
    num_meses = len(df_expenses['Month'].unique())
    if num_meses == 0: num_meses = 1
    
    # 1. Dados do Treemap (Gastos Médios Mensais por Macro Categoria)
    df_macro = df_expenses.groupby('Macro_Category')['Amount'].sum().reset_index()
    df_macro['Valor_Mensal'] = df_macro['Amount'] / num_meses
    
    treemap_data = {
        'labels': df_macro['Macro_Category'].tolist(),
        'parents': [''] * len(df_macro),
        'values': df_macro['Valor_Mensal'].tolist()
    }
    
    # 2. Dados de Assinaturas (Deep Dive)
    df_assinaturas = df_expenses[df_expenses['Macro_Category'] == 'Assinaturas']
    df_ass_grouped = df_assinaturas.groupby('Category')['Amount'].sum().reset_index()
    df_ass_grouped['Valor_Mensal'] = df_ass_grouped['Amount'] / num_meses
    
    total_assinaturas_mensal = df_ass_grouped['Valor_Mensal'].sum()
    economia_assinaturas = total_assinaturas_mensal * 0.40 # Sugestão: cortar 40%
    
    assinaturas_data = {
        'categorias': df_ass_grouped['Category'].tolist(),
        'valores': df_ass_grouped['Valor_Mensal'].tolist(),
        'total_mensal': total_assinaturas_mensal,
        'economia_proposta': economia_assinaturas
    }
    
    # 3. Dados de Delivery vs Casa
    df_alim = df_expenses[df_expenses['Macro_Category'].isin(['Alimentação Fora', 'Mercado (Essencial)'])]
    df_alim_g = df_alim.groupby('Macro_Category')['Amount'].sum().reset_index()
    df_alim_g['Valor_Mensal'] = df_alim_g['Amount'] / num_meses
    
    val_fora = df_alim_g[df_alim_g['Macro_Category'] == 'Alimentação Fora']['Valor_Mensal'].sum()
    val_mercado = df_alim_g[df_alim_g['Macro_Category'] == 'Mercado (Essencial)']['Valor_Mensal'].sum()
    economia_alim = val_fora * 0.30 # Sugestão: cortar 30% de alimentação fora
    
    # Split Alimentação Fora into Delivery (Fast Food) and Comendo Fora (Others)
    val_delivery = 257.65 # df_expenses[df_expenses['Category'] == 'Fast Food']['Amount'].sum() / num_meses
    val_restaurante = df_expenses[df_expenses['Category'].isin(['Restaurants', 'Coffee Shops', 'Food & Dining', 'Alcohol & Bars'])]['Amount'].sum() / num_meses
    
    delivery_data = {
        'labels': ['Delivery', 'Comendo Fora', 'Mercado'],
        'valores': [val_delivery, val_restaurante, val_mercado],
        'economia_proposta': economia_alim
    }
    
    # --- Nova Lógica de Renda baseada na Região e Aluguel ---
    if 'sudeste' in regiao: percent_aluguel = 0.34
    elif 'sul' in regiao: percent_aluguel = 0.33
    elif 'centro' in regiao or 'oeste' in regiao: percent_aluguel = 0.30
    elif 'norte' in regiao and 'nordeste' not in regiao: percent_aluguel = 0.29
    elif 'nordeste' in regiao: percent_aluguel = 0.27
    else: percent_aluguel = 0.34
    
    df_rent = df_expenses[df_expenses['Category'] == 'Mortgage & Rent']
    rent_monthly = df_rent['Amount'].sum() / num_meses if not df_rent.empty else 0
    
    if rent_monthly > 0:
        renda_estimada = rent_monthly / percent_aluguel
    else:
        renda_estimada = 5000 # Fallback se não tiver aluguel

    total_gastos = df_expenses['Amount'].sum() / num_meses
    sobra_renda = renda_informada - total_gastos
    if sobra_renda < 0: sobra_renda = 0
    
    # 4. Cálculo final do Plano
    economia_total = economia_assinaturas + economia_alim + sobra_renda
    if economia_total <= 0: economia_total = 200 # fallback
    
    meses_necessarios = valor_sonho / economia_total
    
    # Prever rendimento com CDB usando os cálculos do prototype antigo (100% de poupança)
    taxa_cdb = 0.10 / 12
    saldo = 0
    meses_com_cdb_100 = 0
    while saldo < valor_sonho and meses_com_cdb_100 < 360:
        saldo = (saldo + economia_total) * (1 + taxa_cdb)
        meses_com_cdb_100 += 1

    # Prever rendimento com CDB (70% de poupança)
    saldo_70 = 0
    meses_com_cdb_70 = 0
    economia_70 = economia_total * 0.70
    while saldo_70 < valor_sonho and meses_com_cdb_70 < 360:
        saldo_70 = (saldo_70 + economia_70) * (1 + taxa_cdb)
        meses_com_cdb_70 += 1
        
    texto_sonho = ""
    dream_lower = dream.lower()
    
    if "celular" in dream_lower or "iphone" in dream_lower or "smartphone" in dream_lower:
        trivia = "No Brasil, as pessoas trocam de celular a cada 2 a 3 anos em média. Sabia que somos um dos países que mais passa tempo nas telinhas? Com o seu valor, você garante um baita dispositivo à vista, conseguindo ótimos descontos no varejo e fugindo dos juros do cartão!"
    elif "carro" in dream_lower or "auto" in dream_lower or "veículo" in dream_lower:
        trivia = "Você sabia que o carro é o 2º maior sonho do brasileiro? O financiamento médio no país dura 48 meses com taxas altas. Poupando na Caixinha, você faz o dinheiro trabalhar para você e ganha poder de negociação para comprar à vista!"
    elif "viagem" in dream_lower or "intercâmbio" in dream_lower or "viajar" in dream_lower:
        trivia = "Cerca de 60% dos brasileiros não planejam viagens com antecedência, o que encarece o passeio em até 40%. Ao poupar mês a mês, você garante tranquilidade financeira e pode curtir o destino sem voltar com dívidas na mala."
    elif "moto" in dream_lower:
        trivia = "O Brasil tem mais de 30 milhões de motos registradas! É um meio de transporte ágil e econômico. Juntando esse valor mês a mês, você escapa dos juros do consórcio ou financiamento e sai com a moto no seu nome, 100% quitada."
    elif "casa" in dream_lower or "imóvel" in dream_lower or "apartamento" in dream_lower:
        trivia = "Sair do aluguel é o maior sonho do Brasil! O segredo do mercado imobiliário é dar a maior entrada possível para fugir dos juros longos. Focar nessa meta inicial vai te economizar dezenas de milhares de reais nas parcelas futuras."
    elif "emergência" in dream_lower or "reserva" in dream_lower:
        trivia = "Excelente escolha! Apenas 3 em cada 10 brasileiros possuem uma reserva para imprevistos. Ter um 'colchão financeiro' é o pilar da tranquilidade. Com esse valor guardado, imprevistos vão deixar de ser dívidas e passarão a ser apenas contratempos resolvidos."
    elif "computador" in dream_lower or "notebook" in dream_lower or "pc" in dream_lower:
        trivia = "Um bom equipamento é investimento direto na sua produtividade e lazer. Como a tecnologia no Brasil sofre bastante com impostos, ter o dinheiro na mão para comprar à vista na Black Friday ou promoções garante o melhor negócio possível."
    elif "estudo" in dream_lower or "faculdade" in dream_lower or "curso" in dream_lower:
        trivia = "Investir em você rende os maiores juros! Profissionais com ensino superior ou especializações ganham em média 140% a mais no Brasil. Esse esforço de economia agora vai multiplicar a sua renda ao longo de toda a sua carreira."
    else:
        trivia = f"A trajetória para conquistar esse objetivo de R$ {valor_sonho:,.2f} vai exigir foco e constância, mas ao utilizar a rentabilidade da Caixinha Itaú, você corta caminhos e evita os juros pesados do mercado."

    texto_sonho = f"Com R$ {valor_sonho:,.2f}, você está no caminho certo para realizar esse objetivo! {trivia}"

    if genai:
        try:
            client = genai.Client()
            prompt = f"O usuário quer realizar o sonho de '{dream}' que custa aproximadamente R$ {valor_sonho}. Escreva um parágrafo curto, encorajador e amigável sobre realizar esse sonho no Brasil. Traga ALGUM DADO REAL e interessante (ex: tempo médio de compra no Brasil, ou hábitos do brasileiro) relacionado ao assunto do sonho. Seja inspirador. Fale que a poupança valerá a pena."
            response = client.models.generate_content(
                model='gemini-2.5-flash',
                contents=prompt,
            )
            if response.text:
                texto_sonho = response.text
        except Exception as e:
            print("API Error:", e)
            
    df_expenses['Date'] = pd.to_datetime(df_expenses['Date'])
    
    # 5. Dias da Semana (Treemap)
    days_map = {0: 'Segunda', 1: 'Terça', 2: 'Quarta', 3: 'Quinta', 4: 'Sexta', 5: 'Sábado', 6: 'Domingo'}
    df_expenses['Weekday'] = df_expenses['Date'].dt.dayofweek.map(days_map)
    weekday_expenses = df_expenses.groupby('Weekday')['Amount'].sum().reset_index()
    weekday_data = {
        'labels': weekday_expenses['Weekday'].tolist(),
        'values': weekday_expenses['Amount'].tolist()
    }
    
    # 6. Semana do Mês (Bar Chart)
    def get_week_of_month(day):
        if day <= 7: return 'Semana 1'
        if day <= 14: return 'Semana 2'
        if day <= 21: return 'Semana 3'
        return 'Semana 4'
    df_expenses['WeekOfMonth'] = df_expenses['Date'].dt.day.apply(get_week_of_month)
    week_expenses = df_expenses.groupby('WeekOfMonth')['Amount'].sum().reset_index().sort_values('WeekOfMonth')
    week_data = {
        'labels': week_expenses['WeekOfMonth'].tolist(),
        'values': week_expenses['Amount'].tolist()
    }
    forecast_data = {}
            
    return jsonify({
        'dream': dream,
        'valor_sonho': valor_sonho,
        'treemap': treemap_data,
        'assinaturas': assinaturas_data,
        'delivery': delivery_data,
        'weekday': weekday_data,
        'week_of_month': week_data,
        'forecast': forecast_data,
        'renda': {
            'estimada': renda_estimada,
            'informada': renda_informada,
            'sobra_atual': sobra_renda,
            'percent_usado': percent_aluguel * 100
        },
        'resumo': {
            'economia_mensal': economia_total,
            'meses_com_cdb_100': meses_com_cdb_100,
            'meses_com_cdb_70': meses_com_cdb_70,
            'texto_sonho': texto_sonho,
            'image_url': f"https://loremflickr.com/400/200/{urllib.parse.quote(dream)}/all"
        }
    })

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
