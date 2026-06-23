import pyautogui as pg
import time as t

# Configurações iniciais do pyautogui
pg.FAILSAFE = True  # Move o mouse para o canto superior esquerdo para abortar
pg.PAUSE = 0.5  # Pausa entre ações para maior confiabilidade

# Inicialização do mouse e teclado
t.sleep(5)  # Aguarda o sistema carregar
pg.move(10, 10, duration=0.5)  # Pequeno movimento do mouse
pg.move(-10, -10, duration=0.5)  # Retorna à posição original
pg.press('shift')  # Pressiona uma tecla inofensiva para ativar o teclado

# Script original

pg.hotkey('win', 'e')
t.sleep(3.5)
pg.hotkey('ctrl', 'l')
pg.write('C:\\Users\\ssfa64\\Desktop\\dev\\Robos\\AGENDA_DE_PRAZOS')
t.sleep(3.5)
pg.press('enter')
t.sleep(3.5)
pg.click(x=500, y=500)
t.sleep(2)
pg.write('contigencia.py')
t.sleep(2)
pg.press('enter')