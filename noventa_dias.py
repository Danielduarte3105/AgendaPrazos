import re
import os
import time as t
import shutil
import datetime
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from playwright.sync_api import Playwright, sync_playwright, expect

def run(playwright: Playwright) -> None:
    # Obtém a data e hora atuais
    current_time = datetime.datetime.now()
    formatted_time = current_time.strftime("%d_%m_%Y_%H_%M")
    
    # Define o nome do arquivo com base na data e hora atuais
    new_filename = f"{formatted_time}_90_DIAS_SEM_ANDAMENTOS.xlsx"

    # Inicializa o navegador
    browser = playwright.chromium.launch(headless=False)
    context = browser.new_context()
    page = context.new_page()

    try:
        # Acessa a página de login
        page.goto("https://w959.legaleweb.com.br/Acesso?ReturnUrl=%2fHome")
        
        # Faz login
        page.locator("div").filter(has_text="person Usuário").nth(3).click()
        page.locator("#Usuario").click()
        page.locator("#Usuario").fill("Daniel Duarte")
        page.locator("#Usuario").press("Tab")
        page.locator("#Senha").fill("Dsilva@2024")
        page.get_by_role("button", name="Acessar").click()

        # Navega até o relatório
        page.get_by_role("button", name="gavel Processo").click()
        page.get_by_role("link", name="Relatório").click()

        t.sleep(1)  # Espera 1 segundo para garantir que a página carregou

        # Seleciona a opção ROBO_AGENDA_DE_PRAZOS na lista suspensa
        page.locator("xpath=/html/body/div[4]/div[1]/form[1]/div[1]/div[1]/div[1]/div[2]/div/div/select").select_option("90+")
        #/html/body/div[4]/div[1]/form[1]/div[1]/div[1]/div[1]/div[2]/div/div/select/option[2]
        t.sleep(1)  # Espera 1 segundo para garantir que a página carregou        
        page.locator("xpath=/html/body/div[4]/div[1]/form[1]/div[1]/div[3]/div[2]/div/div/div/ul/li[2]/a").click()

        t.sleep(1)  # Espera 1 segundo para garantir que a página carregou

        page.locator("xpath=/html/body/div[4]/div[1]/form[1]/div[1]/div[3]/div[2]/div/div/div/div[2]/div[1]/div/div[2]/div[2]/div[6]/div[1]/div[2]/label/input[3]").fill("90")
        
        t.sleep(15)  # Espera 1 segundo para garantir que a página carregou

        # Aguarda o botão de pesquisa estar visível (máximo 5s)
        page.wait_for_selector("xpath=/html/body/div[4]/div[1]/form[1]/div[1]/div[5]/button", timeout=5000)
        t.sleep(1)  # Espera 1 segundo para garantir que a página carregou
        # Clica no botão de pesquisa
        page.locator("xpath=/html/body/div[4]/div[1]/form[1]/div[1]/div[5]/button").click()
        t.sleep(1)  # Espera 1 segundo para garantir que a página carregou
        # Aguarda os resultados (máximo 3s)
        page.wait_for_timeout(3000)
        t.sleep(1)  # Espera 1 segundo para garantir que a página carregou
        # Rola a página para baixo até o final para habilitar o botão de impressão
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        t.sleep(1)  # Espera 1 segundo para garantir que a página carregou
        # Aguarda o botão de impressão estar visível e habilitado (máximo 5s)
        page.wait_for_selector("xpath=/html/body/div[4]/div[1]/form[1]/div[3]/button[1]", timeout=5000)
        t.sleep(1)  # Espera 1 segundo para garantir que a página carregou
        # Clica no botão de imprimir relatório
        page.locator("xpath=/html/body/div[4]/div[1]/form[1]/div[3]/button[1]").click()
        t.sleep(1)  # Espera 1 segundo para garantir que a página carregou
        # Aguarda o download (máximo 5 minutos)
        try:
            with page.expect_download(timeout=300000) as download_info:
                page.wait_for_timeout(3000)  # Pequena espera após o clique para iniciar o download
            download = download_info.value
            download_path = download.path()

            # Define os caminhos
            destination_folder = r"Z:\90_DIAS_SEM_ANDAMENTOS"
            destination_path = os.path.join(destination_folder, new_filename)

            # Cria a pasta de destino se não existir
            os.makedirs(destination_folder, exist_ok=True)

            # Copia e renomeia o arquivo
            shutil.copy(download_path, destination_path)

            # Remove arquivos D+15
            fifteen_days_ago = current_time - datetime.timedelta(days=15)
            
            for filename in os.listdir(destination_folder):
                if filename.endswith(".xlsx") and filename != new_filename:
                    try:
                        file_date_str = filename.split("_")[0:3]
                        file_date = datetime.datetime.strptime("_".join(file_date_str), "%d_%m_%Y")
                        if file_date <= fifteen_days_ago:
                            os.remove(os.path.join(destination_folder, filename))
                    except (ValueError, IndexError):
                        continue

            # Configura o e-mail
            sender_email = "daniel.silva@sfa.adv.br"  # Substitua pelo seu e-mail
            password = "Dan13l@0107"  # Substitua pela sua senha
            recipients = ["daniel.silva@sfa.adv.br"]
            # cc_recipients = ["frederico.fernandes@sfa.adv.br", "lucas.renault@sfa.adv.br", "osvaldo.marmo@sfa.adv.br", "orion.franca@sfa.adv.br", "mateus.estevam@sfa.adv.br"]
            
            msg = MIMEMultipart()
            msg['From'] = sender_email
            msg['To'] = ", ".join(recipients)
            # msg['Cc'] = ", ".join(cc_recipients)
            msg['Subject'] = f"[E-MAIL AUTOMÁTICO] - PASTAS COM 90 DIAS SEM ANDAMENTOS - {formatted_time}"

            body = f"Prezados, está salva em nossa pasta Pública, relatório com mais de 90 dias sem andamentos | {formatted_time}. Atenciosamente, Daniel Duarte."
            msg.attach(MIMEText(body, 'plain'))

            # Anexa o arquivo
            with open(destination_path, "rb") as attachment:
                part = MIMEBase("application", "octet-stream")
                part.set_payload(attachment.read())
            
            encoders.encode_base64(part)
            
            part.add_header(
                "Content-Disposition",
                f"attachment; filename= {new_filename}"
            )
            
            msg.attach(part)

            # Envia o e-mail
            with smtplib.SMTP_SSL("suitesmtp.penso.com.br", 465) as server:  # Ajuste para seu provedor de e-mail
                server.login(sender_email, password)
                server.send_message(msg)
            
            print("E-mail enviado com sucesso!")

        except Exception as e:
            print(f"Erro ao realizar o download: {str(e)}")
            # Opcional: adicionar log ou ação alternativa se o download falhar
            return

    finally:
        # Fecha o navegador
        context.close()
        browser.close()

with sync_playwright() as playwright:
    run(playwright)