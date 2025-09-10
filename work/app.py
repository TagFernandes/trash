# -*- coding: utf-8 -*-

from flask import Flask, render_template, abort

# Inicializa a aplicação Flask
app = Flask(__name__,
            static_folder='static',
            template_folder='templates')

# Dicionário com os dados dos sistemas
systems_data = {
    'SIAAF': {
        'nome_completo': 'Sistema de Administração e Finanças',
        'visivel_noc': True,
        'abrir_incidente': True,
        'empresa': 'Empresa Alpha',
        'grupo': 'Grupo de Suporte A',
        'fila': 'Fila de Alta Prioridade',
        'horarios_funcionamento_sistema': {"inicio": "08:00", "fim": "18:00"},
        'dias_funcionamento_sistema': {
            "segunda": True, "terca": True, "quarta": True,
            "quinta": True, "sexta": True, "sabado": False, "domingo": False
        }
    },
    'SIBDO': {
        'nome_completo': 'Sistema de BI e Decisões Operacionais',
        'visivel_noc': False,
        'abrir_incidente': True,
        'empresa': 'Empresa Bravo',
        'grupo': 'Grupo de Operações B',
        'fila': 'Fila Geral',
        'horarios_funcionamento_sistema': {"inicio": "09:00", "fim": "20:00"},
        'dias_funcionamento_sistema': {
            "segunda": True, "terca": True, "quarta": True,
            "quinta": True, "sexta": True, "sabado": True, "domingo": False
        }
    },
    'SIIMLO': {
        'nome_completo': 'Sistema de Infraestrutura e Monitoramento',
        'visivel_noc': True,
        'abrir_incidente': False, # Como este é falso, os dados abaixo não serão mostrados
        'empresa': 'Empresa Charlie',
        'grupo': 'Grupo de Infraestrutura C',
        'fila': 'Fila de Monitoramento',
        'horarios_funcionamento_sistema': {"inicio": "00:00", "fim": "23:59"},
        'dias_funcionamento_sistema': {
            "segunda": True, "terca": True, "quarta": True,
            "quinta": True, "sexta": True, "sabado": True, "domingo": True
        }
    },
}


@app.route('/')
def index():
    """
    Rota principal que renderiza a página index.html,
    passando a lista de sistemas para o menu de navegação.
    """
    return render_template('index.html', systems=systems_data)

# --- NOVA ROTA ADICIONADA ---
@app.route('/system/<system_name>')
def system_detail(system_name):
    """
    Rota dinâmica para exibir os detalhes de um sistema específico.
    Recebe o nome do sistema pela URL.
    """
    # Busca os dados do sistema no dicionário
    system_info = systems_data.get(system_name)
    
    # Se o sistema não for encontrado, retorna um erro 404
    if not system_info:
        abort(404, description="Sistema não encontrado")
        
    # Renderiza o template de detalhes, passando as informações do sistema
    return render_template('system_detail.html', system_name=system_name, system=system_info)


if __name__ == '__main__':
    # Executa a aplicação em modo de debug
    app.run(debug=True)

