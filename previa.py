"""Prévia da voz: o launcher chama quando a pessoa troca a voz (Configurações, linha Voz). Toca uma amostra com a config atual."""
import psutil
psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)  # nunca disputa CPU com jogo
import caminhos, ouvir
import sounddevice as sd

FRASE = "Olá, eu sou o Jarvis. Agora faz 24 graus. Tocando Shape of You, de Ed Sheeran."  # o nome em inglês mostra a diferença entre Misto e Tudo PT

if __name__ == "__main__":
    ouvir.ambiente_da_voz(caminhos.config())
    r = ouvir.fala_audio(FRASE)
    if r: sd.play(*r); sd.wait()
