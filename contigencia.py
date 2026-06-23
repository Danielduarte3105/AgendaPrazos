import os
import time as t
import datetime
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from playwright.sync_api import Playwright, sync_playwright


def _get_required_env(var_name: str) -> str:
    value = os.getenv(var_name)
    if not value:
        raise RuntimeError(f"Variavel de ambiente obrigatoria ausente: {var_name}")
    return value


def _split_recipients(raw_value: str) -> list[str]:
    return [item.strip() for item in raw_value.split(",") if item.strip()]


def _destination_folder() -> str:
    # Em VPS normalmente nao existe unidade mapeada (como Z:).
    # Permite configurar um destino customizado via variavel de ambiente.
    default_folder = os.path.join(os.getcwd(), "saida_contingencia")
    return os.getenv("AGENDA_CONTINGENCIA_DIR", default_folder)

def run(playwright: Playwright) -> None:
    # Obtém a data e hora atuais
    current_time = datetime.datetime.now()
    formatted_time = current_time.strftime("%d_%m_%Y_%H_%M")
    
    # Define o nome do arquivo com base na data e hora atuais
    new_filename = f"{formatted_time}_AGENDA_DE_PRAZOS_CONTINGÊNCIA.xlsx"

    # Inicializa o navegador em modo headless para execucao sem interface grafica.
    browser = playwright.chromium.launch(
        headless=True,
        args=["--no-sandbox", "--disable-dev-shm-usage"],
    )
    context = browser.new_context(accept_downloads=True)
    page = context.new_page()

    try:
        # Acessa a página de login
        page.goto("https://w959.legaleweb.com.br/Acesso?ReturnUrl=%2fHome")
        
        # Faz login
        page.locator("div").filter(has_text="person Usuário").nth(3).click()
        page.locator("#Usuario").click()
        page.locator("#Usuario").fill(_get_required_env("AGENDA_USUARIO"))
        page.locator("#Usuario").press("Tab")
        page.locator("#Senha").fill(_get_required_env("AGENDA_SENHA"))
        page.get_by_role("button", name="Acessar").click()

        # Navega até o relatório
        page.get_by_role("button", name="gavel Processo").click()
        page.get_by_role("link", name="Relatório").click()

        t.sleep(1)  # Espera 1 segundo para garantir que a página carregou

        # Seleciona a opção ROBO_AGENDA_DE_PRAZOS na lista suspensa
        page.locator("xpath=/html/body/div[4]/div[1]/form[1]/div[1]/div[1]/div[1]/div[2]/div/div/select").select_option("ROBO_AGENDA_DE_PRAZOS")
        t.sleep(1)  # Espera 1 segundo para garantir que a página carregou        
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
        # Aguarda o download (maximo 5 minutos)
        try:
            with page.expect_download(timeout=300000) as download_info:
                page.locator("xpath=/html/body/div[4]/div[1]/form[1]/div[3]/button[1]").click()
            download = download_info.value

            # Define os caminhos
            destination_folder = _destination_folder()
            destination_path = os.path.join(destination_folder, new_filename)

            # Cria a pasta de destino se não existir
            os.makedirs(destination_folder, exist_ok=True)

            # Salva o arquivo baixado no destino final.
            download.save_as(destination_path)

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
            sender_email = _get_required_env("AGENDA_EMAIL_REMETENTE")
            password = _get_required_env("AGENDA_EMAIL_SENHA")
            recipients = _split_recipients(_get_required_env("AGENDA_EMAIL_PARA"))
            cc_recipients = _split_recipients(os.getenv("AGENDA_EMAIL_CC", ""))
            smtp_host = os.getenv("AGENDA_SMTP_HOST", "suitesmtp.penso.com.br")
            smtp_port = int(os.getenv("AGENDA_SMTP_PORT", "465"))
            
            msg = MIMEMultipart()
            msg['From'] = sender_email
            msg['To'] = ", ".join(recipients)
            msg['Cc'] = ", ".join(cc_recipients)
            msg['Subject'] = f"AGENDA DE PRAZOS - CONTINGÊNCIA - {formatted_time}"

            body = f"Prezados, segue em anexo a agenda de prazos referente ao dia {formatted_time}. Atenciosamente, Daniel Duarte."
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
            with smtplib.SMTP_SSL(smtp_host, smtp_port) as server:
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

if __name__ == "__main__":
    with sync_playwright() as playwright:
        run(playwright)
