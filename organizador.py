import os
import shutil
import time
import io
from pathlib import Path
from typing import List, Optional
import unicodedata
import google.generativeai as genai
from PIL import Image
import fitz  # PyMuPDF
from tqdm import tqdm
from dotenv import load_dotenv

# Configurações
load_dotenv()
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
genai.configure(api_key=GOOGLE_API_KEY)

# Modelo Gemini (gemini-1.5-flash é o mais estável para visão no momento)
model = genai.GenerativeModel('gemini-2.5-flash-lite')

# Pastas Base
BASE_INPUT = Path(r"c:\Users\User\Desktop\HUB\Testes_api_oficial\Tiny\teste\ia_separadora\Leitor de Docs Manu Emp")
BASE_OUTPUT = Path(r"c:\Users\User\Desktop\HUB\Testes_api_oficial\Tiny\teste\ia_separadora\output_agrupado")

EXTENSIONS = {'.pdf', '.jpg', '.jpeg', '.png', '.bmp', '.tiff'}

def get_image_from_file(file_path: Path) -> Optional[Image.Image]:
    """Converte PDF ou imagem em um objeto PIL Image para o Gemini."""
    try:
        if file_path.suffix.lower() == '.pdf':
            # Usa PyMuPDF (fitz) para converter a primeira página em imagem (sem precisar de Poppler)
            doc = fitz.open(file_path)
            if doc.page_count > 0:
                page = doc.load_page(0)  # Primeira página
                pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))  # Zoom de 2x para melhor qualidade
                img_data = pix.tobytes("png")
                doc.close()
                return Image.open(io.BytesIO(img_data))
        else:
            return Image.open(file_path)
    except Exception as e:
        print(f"Erro ao processar {file_path.name}: {e}")
    return None

import difflib

def get_existing_categories(company_name: str) -> List[str]:
    """Lê as pastas já existentes no diretório de saída para a empresa atual."""
    company_output_dir = BASE_OUTPUT / company_name
    if not company_output_dir.exists():
        return []
    return [d.name for d in company_output_dir.iterdir() if d.is_dir()]

def find_best_match(category: str, existing_categories: List[str], threshold: float = 0.8) -> str:
    """Usa fuzzy matching para encontrar a categoria mais parecida já existente."""
    if not existing_categories:
        return category
    
    matches = difflib.get_close_matches(category, existing_categories, n=1, cutoff=threshold)
    return matches[0] if matches else category

def classify_layout(image: Image.Image, existing_categories: List[str]) -> str:
    """Usa o Gemini Vision para classificar o layout, considerando categorias já existentes."""
    categories_str = ", ".join(existing_categories) if existing_categories else "Nenhuma categoria ainda"
    
    prompt = (
        "Você é um especialista em classificação de documentos por layout visual. "
        "Analise a imagem e identifique o tipo de documento baseado APENAS no layout. "
        f"\n\nCATEGORIAS JÁ EXISTENTES: [{categories_str}]"
        "\n\nINSTRUÇÕES:"
        "\n1. Se o documento se encaixar perfeitamente em uma das CATEGORIAS JÁ EXISTENTES, use EXATAMENTE o mesmo nome."
        "\n2. Se for um layout novo, crie um nome curto (máximo 3 palavras) sem acentos."
        "\n3. Responda APENAS com o nome da categoria."
        "\n4. Exemplos de nomes: 'Comprovante Pix Itau', 'Boleto Bancario', 'Nota Fiscal Servico'."
    )
    
    try:
        response = model.generate_content([prompt, image])
        category = response.text.strip().title()
        # Normalização final para remover acentos residuais
        nfkd_form = unicodedata.normalize('NFKD', category)
        category = "".join([c for c in nfkd_form if not unicodedata.combining(c)])
        return "".join(c for c in category if c.isalnum() or c.isspace()).strip()
    except Exception as e:
        print(f"Erro na API Gemini: {e}")
        return "Erro De Classificacao"

def process_recursive():
    """Percorre as pastas das empresas e seus arquivos recursivamente."""
    if not BASE_INPUT.exists():
        print(f"Erro: Pasta de entrada {BASE_INPUT} não encontrada.")
        return

    companies = [d for d in BASE_INPUT.iterdir() if d.is_dir()]
    
    if not companies:
        print("Nenhuma subpasta de empresa encontrada.")
        return

    print(f"Iniciando processamento de {len(companies)} empresas...")

    for company_path in companies:
        company_name = company_path.name
        print(f"\n>>> Empresa: {company_name}")
        
        # Monitor de categorias locais (Memória Semântica)
        active_categories = get_existing_categories(company_name)
        
        files_to_process = []
        for ext in EXTENSIONS:
            files_to_process.extend(list(company_path.rglob(f"*{ext}")))
            files_to_process.extend(list(company_path.rglob(f"*{ext.upper()}")))

        if not files_to_process:
            continue

        for file_path in tqdm(files_to_process, desc=f"Lendo {company_name}"):
            if ".gemini" in str(file_path) or "output_agrupado" in str(file_path):
                continue

            img = get_image_from_file(file_path)
            if img:
                # 1. Classificação via IA com contexto de categorias já existentes
                suggested_cat = classify_layout(img, active_categories)
                
                # 2. Refinamento via Fuzzy Matching (Garante unificação de nomes parecidos)
                final_category = find_best_match(suggested_cat, active_categories)
                
                # 3. Atualiza memória local se for uma categoria nova
                if final_category not in active_categories:
                    active_categories.append(final_category)
                
                dest_dir = BASE_OUTPUT / company_name / final_category
                dest_dir.mkdir(parents=True, exist_ok=True)
                
                dest_path = dest_dir / file_path.name
                
                try:
                    shutil.copy2(file_path, dest_path)
                except Exception as e:
                    print(f"Erro ao copiar {file_path.name}: {e}")
                
                time.sleep(1) # Rate limit safety

if __name__ == "__main__":
    process_recursive()
    print("\nProcessamento concluído com sucesso!")
