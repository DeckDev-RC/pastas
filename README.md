# Organizador Visual de Documentos (IA)

Este projeto utiliza o Google Gemini 1.5 Flash para agrupar documentos baseando-se no layout visual, preservando a estrutura de pastas por empresa e copiando os arquivos para um novo ambiente organizado.

## 🛠️ Configuração

1. **Instale as dependências do Python:**
   ```bash
   pip install -r requirements.txt
   ```

2. **PDF Support (PyMuPDF):**
   - O projeto agora usa a biblioteca `pymupdf`, que já vem com tudo o que precisa. 
   - **Não é mais necessário instalar o Poppler manualmente.**

3. **Chave da API:**
   - Crie um arquivo `.env` (já deixei um modelo) e insira sua `GOOGLE_API_KEY`.
   - Pegue sua chave em: [aistudio.google.com](https://aistudio.google.com/).

## 🚀 Como usar

Basta executar o script principal:

```bash
python organizador.py
```

## 📁 Funcionamento

- **Entrada:** O script analisa recursivamente a pasta `Leitor de Docs Manu Emp`.
- **Processamento:** 
  - Converte a primeira página de PDFs em imagem.
  - Envia para o Gemini classificar o layout.
  - Cria categorias automáticas como "Comprovante PIX Itaú", "Boleto Bancário", etc.
- **Saída:** Copia os arquivos para `output_agrupado/[Empresa]/[Categoria]/`.
  - Os arquivos originais **não são alterados**.
