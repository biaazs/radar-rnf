"""
Modelo de qualidade usado pelo Radar RNF.

Usamos as 8 caracteristicas de qualidade do produto da ISO/IEC 25010 (versao de 2011,
a mais usada em material didatico). Elas servem de "taxonomia": todo requisito nao
funcional (RNF) sugerido pela IA precisa ser classificado em UMA delas.

Para cada caracteristica guardamos "pistas" (palavras que, quando aparecem numa
historia de usuario, indicam que aquele tipo de RNF provavelmente esta escondido ali).
As pistas sao usadas pela parte deterministica (sem IA) da ferramenta.
"""

CARACTERISTICAS = {
    "Adequação Funcional": [
        "calcular", "calculo", "corretamente", "correto", "exato", "validar",
    ],
    "Eficiência de Desempenho": [
        "rapido", "rapida", "rapidamente", "tempo", "segundos", "demora", "lento", "instantaneo",
        "muitos usuarios", "simultaneo", "pico", "carregar",
    ],
    "Compatibilidade": [
        "integrar", "integracao", "api", "exportar", "importar", "whatsapp",
        "e-mail", "email", "google agenda", "sistema da universidade", "outro sistema",
    ],
    "Usabilidade": [
        "facil", "facilmente", "intuitivo", "intuitiva", "lembrete", "simples", "amigavel", "idoso", "idosos",
        "acessivel", "deficiencia", "leitor de tela", "poucos cliques", "entender",
    ],
    "Confiabilidade": [
        "sempre", "disponivel", "24h", "24 horas", "falha", "offline", "sem internet",
        "backup", "perder", "recuperar", "nao pode cair", "cair", "caia",
        "fora do ar",
    ],
    "Segurança": [
        "senha", "login", "dados pessoais", "cpf", "prontuario", "sigilo", "sigiloso",
        "privacidade", "lgpd", "acesso", "permissao", "autorizado", "historico medico",
        "pagamento", "cartao", "seguro", "segura", "seguranca",
    ],
    "Manutenibilidade": [
        "alterar", "configurar", "configuravel", "atualizar regras", "personalizar",
        "parametrizar",
    ],
    "Portabilidade": [
        "celular", "smartphone", "android", "iphone", "ios", "navegador", "tablet",
        "computador", "aplicativo", "app",
    ],
}

NOMES_CARACTERISTICAS = list(CARACTERISTICAS.keys())
