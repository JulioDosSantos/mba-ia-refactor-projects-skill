from typing import Optional

from models.usuario_model import UsuarioModel, verify_password


class UsuarioController:
    def __init__(self, usuario_model: UsuarioModel):
        self._usuarios = usuario_model

    def listar(self) -> dict:
        return {"status": "ok", "data": self._usuarios.listar_todos()}

    def buscar(self, usuario_id: int) -> dict:
        usuario = self._usuarios.buscar_por_id(usuario_id)
        if not usuario:
            return {"status": "not_found"}
        return {"status": "ok", "data": usuario}

    def criar(self, payload: Optional[dict]) -> dict:
        if not payload:
            return {"status": "invalid", "error": "Dados inválidos"}
        nome = (payload.get("nome") or "").strip()
        email = (payload.get("email") or "").strip()
        senha = payload.get("senha") or ""
        if not nome or not email or not senha:
            return {"status": "invalid", "error": "Nome, email e senha são obrigatórios"}
        if self._usuarios.buscar_por_email(email):
            return {"status": "conflict", "error": "Email já cadastrado"}

        novo_id = self._usuarios.criar(nome, email, senha)
        return {"status": "created", "data": {"id": novo_id}}

    def login(self, payload: Optional[dict]) -> dict:
        if not payload:
            return {"status": "invalid", "error": "Dados inválidos"}
        email = (payload.get("email") or "").strip()
        senha = payload.get("senha") or ""
        if not email or not senha:
            return {"status": "invalid", "error": "Email e senha são obrigatórios"}

        usuario = self._usuarios.buscar_por_email(email)
        if not usuario or not verify_password(senha, usuario["senha"]):
            return {"status": "unauthorized"}

        public = {k: v for k, v in usuario.items() if k != "senha"}
        return {"status": "ok", "data": public}
