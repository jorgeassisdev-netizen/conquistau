import json
import time
import os

# Simulando um Tópico Kafka através de um arquivo de log (Append-only)
TOPIC_FILE = 'kafka_topic_transacoes.jsonl'

print("🔄 Conectando ao Core do Itaú (Simulação Kafka)...")
# Cria o arquivo limpo ao iniciar o produtor
open(TOPIC_FILE, 'w').close()
print("✅ Conectado com Sucesso! Tópico 'transacoes-tempo-real' escutando...\n")

def gerar_compra(valor, descricao, categoria):
    compra = {
        "id_cliente": "12345_user",
        "valor": valor,
        "descricao_bruta": descricao,
        "categoria_inferida": categoria,
        "timestamp": time.time()
    }
    
    # Publica a compra no "tópico"
    with open(TOPIC_FILE, 'a', encoding='utf-8') as f:
        f.write(json.dumps(compra) + '\n')
    
    print("-" * 50)
    print(f"🛒 [MAQUININHA ITAÚ] Transação Aprovada!")
    print(f"   Descrição: {descricao}")
    print(f"   Valor: R$ {valor:.2f}")
    print(f"   Categoria (Open Finance): {categoria}")
    print(f"📡 [KAFKA] Evento disparado em milissegundos!")
    print("-" * 50)

if __name__ == "__main__":
    print("==================================================")
    print("  MÓDULO 1: SIMULADOR DE INGESTÃO EM TEMPO REAL")
    print("==================================================")
    print("Aperte ENTER para passar o cartão em um Fast Food...")
    input()
    gerar_compra(85.50, "PAG*MCDONALDS SAO PAULO", "Fast Food")
    
    print("\nAperte ENTER para passar o cartão no Shopping...")
    input()
    gerar_compra(450.00, "PAG*ZARA MODAS", "Shopping")
    
    print("\nAperte ENTER para simular pagamento de aluguel (Deve ser ignorado pela IA)...")
    input()
    gerar_compra(1500.00, "TED*IMOBILIARIA LTDA", "Mortgage & Rent")
    
    print("\nSimulação de mensageria concluída!")
