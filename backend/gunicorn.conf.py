import os

# O Render informa a porta em PORT; no Compose, o padrão continua sendo 8000.
bind = f"0.0.0.0:{os.getenv('PORT', '8000')}"
# As threads compartilham memória neste worker; outro processo teria sua própria cópia.
workers = 1
threads = 4
