"""Entry point para o PyInstaller (que precisa de um script, não de `-m`).

O executável Windows chama este arquivo; sem argumentos, coleta todas as fontes,
gera `output/` e abre o viewer no navegador.
"""

from get_design_data.__main__ import main

if __name__ == "__main__":
    main()
