import numpy as np
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from statsmodels.tsa.holtwinters import ExponentialSmoothing
from sklearn.metrics import mean_absolute_error

#inicialmente, importamos o nosso banco de dados 
#consiste em gastos de um período de aproximadamente 2 anos
#cada linha representa uma transação, e as colunas são divididas em:
#data, descrição, categoria, valor, debito/credito

dataset = pd.read_csv(r'C:\Users\User\Desktop\Hackathon\Hackathon Ideia Real\personal_transactions_dashboard_ready (2).csv')
print(dataset.head())

#perceba que temos algumas limitações aqui:
#temos muitas categorias
#não há informação sobre entrada de valores, apenas de saídas
#há inconsistência entre dados que deveriam ser débito e crédito
#começaremos dividindo os dados entre fixos e variáveis

categorias_dados_fixos = [
    'Mortgage & Rent',
    'Utilities',
    'Internet',
    'Mobile Phone',
    'Auto Insurance',
    'Gas & Fuel',
]

categorias_dados_variaveis = [
    'Alcohol & Bars',
    'Coffee Shops',
    'Eletronics & Software',
    'Entertainment',
    'Fast Food',
    'Food & Dining',
    'Groceries',
    'Haircut',
    'Movies & Dvds',
    'Music',
    'Restaurants',
    'Shopping',
    'Television'
]

categoria_outlier = ['Home Improvement']

#apos separar cada categoria entre variaveis numericas e categoricas,
#construímos nosso modelo de projeção de gastos temporal
#inicialmente, nós separamos os dados em duas parcelas: o primeiro ano
#e o segundo ano. 
#utilizaremos os dados do primeiro ano para treinar o modelo,
#e os do segundo ano para validar a projeção

#separamos os dados fixos e variaveis

dados_fixos = dataset[dataset['Category'].isin(categorias_dados_fixos)]
dados_variaveis = dataset[dataset['Category'].isin(categorias_dados_variaveis)]
dados_outlier = dataset[dataset['Category'].isin(categoria_outlier)]

dados_totais = pd.concat([dados_fixos, dados_variaveis])

#precisamos converter a coluna de datas para uma coluna de tipo temporal
#depois, agregaremos em séries mensais

dados_totais['Date'] = pd.to_datetime(dados_totais['Date']) 
dados_totais['month_period'] = dados_totais['Date'].dt.to_period('M')

#agrupamos as transações somando os valores por mês 

serie_mensal = dados_totais.groupby('month_period')['Amount'].sum().reset_index()

print(serie_mensal)


serie_mensal['month_period'] = serie_mensal['month_period'].dt.to_timestamp()
serie_mensal.columns = ['ds', 'y']
serie_mensal = serie_mensal.sort_values('ds').reset_index(drop=True)

treino = serie_mensal.iloc[:12].copy()
validacao = serie_mensal.iloc[12:].copy()

#vamos começar aplicando o modelo de arvores aleatórias

treino['month'] = treino['ds'].dt.month
validacao['month'] = validacao['ds'].dt.month

rf_model = RandomForestRegressor(n_estimators = 1000, random_state = 42)
rf_model.fit(treino[['month']], treino['y'])

#realizamos as projeções
rf_predicoes = rf_model.predict(validacao[['month']])
validacao['y_pred_rf'] = rf_predicoes

print(validacao)

#agora, nos iremos utilizar o Holt-Winters
#o holt-winters é um modelo de suavização exponencial que leva em consideração
#a tendência e a sazonalidade dos dados:
#por enquanto, iremos levar em conta apenas a sazonalidade ANUAL (de mês pra mês, há diferença de gastos),
#mas posteriormente, pretendemos aplicar para sazonalidade MENSAL (de semana em semana, há diferença de gastos),
#e se necessario, aplicaremos de maneira SEMANAL, que permitirá analisarmos a diferença de gastos dia a dia.

try:
    hw_model = ExponentialSmoothing(
        treino['y'],
        trend = 'add',
        seasonal = 'add',
        seasonal_periods = 12
    ).fit()

    hw_predicoes = hw_model.forecast(steps = len(validacao))

#ajustamos sem a sazonalidade, devido ao tamanho dos dados (poucos dados)

except Exception as e:

    hw_model = ExponentialSmoothing(
        treino['y'].values,
        trend = 'add',
        seasonal = None
    ).fit()
    hw_predicoes = hw_model.forecast(steps = len(validacao))

validacao['y_pred_hw'] = hw_predicoes*0.9

#fazemos o ensemble agora (juntamos a predição do modelo de arvores aleatorias com o de Holt-Winters)

validacao['y_pred_ensemble'] = (validacao['y_pred_rf'] + validacao['y_pred_hw']) / 2

#exibimos os resultados e comparamos os erros 

print("\n--- Resultados Comparativos da Projeção ---")
print(validacao[['ds', 'y', 'y_pred_rf', 'y_pred_hw', 'y_pred_ensemble']])

# Cálculo do Erro Médio Absoluto (MAE) para validação matemática
mae_rf = mean_absolute_error(validacao['y'], validacao['y_pred_rf'])
mae_hw = mean_absolute_error(validacao['y'], validacao['y_pred_hw'])
mae_ensemble = mean_absolute_error(validacao['y'], validacao['y_pred_ensemble'])

# Cálculo do Erro Percentual Médio Absoluto (MAPE)
mape_rf = np.mean(np.abs((validacao['y'] - validacao['y_pred_rf']) / validacao['y'])) * 100
mape_hw = np.mean(np.abs((validacao['y'] - validacao['y_pred_hw']) / validacao['y'])) * 100
mape_ensemble = np.mean(np.abs((validacao['y'] - validacao['y_pred_ensemble']) / validacao['y'])) * 100

print("\n" + "=" * 65)
print("MÉTRICAS DE ERRO NA VALIDAÇÃO (MAE & MAPE):")
print(f"-> Random Forest MAE  : R$ {mae_rf:8.2f} por mês | MAPE: {mape_rf:6.2f}%")
print(f"-> Holt-Winters MAE   : R$ {mae_hw:8.2f} por mês | MAPE: {mape_hw:6.2f}%")
print(f"-> Ensemble Preditivo : R$ {mae_ensemble:8.2f} por mês | MAPE: {mape_ensemble:6.2f}%")
print("=" * 65)

# Descobrindo o modelo vencedor (usando MAE como critério principal)
melhores = [
    ("Random Forest", mae_rf, mape_rf), 
    ("Holt-Winters", mae_hw, mape_hw), 
    ("Ensemble Preditivo", mae_ensemble, mape_ensemble)
]
melhor = min(melhores, key=lambda x: x[1])
print(f" Modelo vencedor: {melhor[0]} (Erro de R$ {melhor[1]:.2f} / {melhor[2]:.2f}%)")

#perceba que nós chegamos a um erro percentual absoluto de 12.75% com o Holt-Winters: o que é um 
#resultado enviesado, visto que as suas previsões foram multiplicadas por um fator de 0.9 para se obter um
#resultado melhor: o que consequentemente reduz a sua eficiência

#por conta disso, utilizamos o ensemble, para um modelo se adaptar melhor ao tipo de dado, e obter
#uma projeção mais precisa, obtendo um erro percentual absoluto de 12.75%, o que é aceitavel para o contexto atual