from flask import Blueprint, jsonify, request

from controllers.produto_controller import ProdutoController


def build_produto_blueprint(controller: ProdutoController) -> Blueprint:
    bp = Blueprint("produtos", __name__)

    @bp.get("/produtos")
    def listar():
        result = controller.listar()
        return jsonify({"dados": result["data"], "sucesso": True}), 200

    @bp.get("/produtos/busca")
    def buscar_filtrado():
        result = controller.buscar_filtrado(
            termo=request.args.get("q", ""),
            categoria=request.args.get("categoria"),
            preco_min=request.args.get("preco_min"),
            preco_max=request.args.get("preco_max"),
        )
        if result["status"] == "invalid":
            return jsonify({"erro": result["error"]}), 400
        return jsonify({"dados": result["data"], "total": result["total"], "sucesso": True}), 200

    @bp.get("/produtos/<int:produto_id>")
    def buscar(produto_id):
        result = controller.buscar(produto_id)
        if result["status"] == "not_found":
            return jsonify({"erro": "Produto não encontrado", "sucesso": False}), 404
        return jsonify({"dados": result["data"], "sucesso": True}), 200

    @bp.post("/produtos")
    def criar():
        result = controller.criar(request.get_json(silent=True))
        if result["status"] == "invalid":
            return jsonify({"erro": result["error"]}), 400
        return jsonify({"dados": result["data"], "sucesso": True, "mensagem": "Produto criado"}), 201

    @bp.put("/produtos/<int:produto_id>")
    def atualizar(produto_id):
        result = controller.atualizar(produto_id, request.get_json(silent=True))
        if result["status"] == "not_found":
            return jsonify({"erro": "Produto não encontrado"}), 404
        if result["status"] == "invalid":
            return jsonify({"erro": result["error"]}), 400
        return jsonify({"sucesso": True, "mensagem": "Produto atualizado"}), 200

    @bp.delete("/produtos/<int:produto_id>")
    def deletar(produto_id):
        result = controller.deletar(produto_id)
        if result["status"] == "not_found":
            return jsonify({"erro": "Produto não encontrado"}), 404
        return jsonify({"sucesso": True, "mensagem": "Produto deletado"}), 200

    return bp
