import numpy as np
import matplotlib.pyplot as plt
import pandas as pd

dataset = pd.read_excel(r'C:\Users\User\Desktop\Hackathon\Hackathon Ideia Real\personal_transactions_dashboard_ready (2).xlsx')
dataset_csv = dataset.to_csv(r'C:\Users\User\Desktop\Hackathon\Hackathon Ideia Real\personal_transactions_dashboard_ready (2).csv', index=False)

dataset['Date'] = pd.to_datetime(dataset['Date'])

debitos = dataset[dataset['Transaction Type'] == 'debit']
creditos = dataset[dataset['Transaction Type'] == 'credit']

plt.plot(debitos['Date'], debitos['Amount'], color='red', label='Débito', alpha=0.6)
plt.plot(creditos['Date'], creditos['Amount'], color='blue', label='Crédito', alpha=0.6)

plt.title('Gastos ao longo do tempo')
plt.xlabel('Data')
plt.ylabel('Valor')
plt.legend()
plt.show()
