# MVP - Agente Transacional (Hackathon Itaú)

Este é o MVP do nosso Agente Transacional Inteligente para Organização Financeira e Metas.

## Como rodar o projeto localmente

1. Certifique-se de ter o Python instalado.
2. Instale as dependências necessárias executando no terminal:
   \pip install flask pandas statsmodels scikit-learn\
3. Inicie o servidor backend:
   \python flask_server.py\
4. Abra o seu navegador e acesse:
   \http://127.0.0.1:5000\

## Estrutura do MVP
- **flask_server.py**: O servidor principal da aplicação que fornece a API e os fluxos de chat.
- **templates/index.html**: O frontend da aplicação (o dashboard e o chat simulado).
- **PROJEÇÃO PY.py**: O nosso modelo preditivo avançado (Holt-Winters + Random Forest) que previu a meta de gastos.
- **personal_transactions_dashboard_ready (2).csv**: O dataset (mock) das transações do cliente (Open Finance).
