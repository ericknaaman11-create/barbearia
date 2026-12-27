SITE DE AGENDAMENTO PARA BARBEARIA

O cliente pode escolher serviços, data, horário livre, informar nome e telefone, deixar observação e indicar Pix, dinheiro ou cartão.

O barbeiro tem painel privado para:
- ver os agendamentos por dia, com telefone e serviços;
- atualizar status (agendado, confirmado, concluído ou cancelado);
- cadastrar, editar, ativar e ocultar serviços e preços;
- bloquear e liberar horários;
- configurar abertura, fechamento e intervalo entre horários;
- trocar a senha.

INSTALAÇÃO NO WINDOWS / VS CODE

py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:ADMIN_USER="dono"
$env:ADMIN_PASSWORD="coloque-uma-senha-forte"
$env:SECRET_KEY="uma-chave-aleatoria-grande"
python app.py

Acesse: http://127.0.0.1:5000
Painel do barbeiro: http://127.0.0.1:5000/admin/login

Se não configurar as variáveis, o primeiro acesso é dono / troque123. Troque a senha imediatamente.
O banco SQLite é criado automaticamente. Pagamento é apenas registrado, não é processado pelo site.
Os preços são exemplos editáveis. Antes de publicar na internet, configure HTTPS, senha forte, backup e proteção dos dados dos clientes.
