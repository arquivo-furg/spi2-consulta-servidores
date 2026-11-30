import os
import re
from datetime import date
from functools import wraps
from threading import BoundedSemaphore

from flask import Flask, jsonify, request
from psycopg.errors import QueryCanceled

from database import get_connection


app = Flask(__name__)
# O limite de buscas é compartilhado pelas threads deste processo.
search_slots = BoundedSemaphore(int(os.getenv("API_MAX_CONCURRENT_REQUESTS", "2")))

ALLOWED_PARAMETERS = {
    "nome",
    "cargo",
    "uf",
    "orgao",
    "similar",
    "limit",
    "page",
    "page_size",
    "situacao",
    "competencia_de",
    "competencia_ate",
}
SITUATION_SOURCES = {"ativo": "carreiras", "aposentado": "aposentados"}
VALID_UFS = {
    "AC",
    "AL",
    "AP",
    "AM",
    "BA",
    "CE",
    "DF",
    "ES",
    "GO",
    "MA",
    "MT",
    "MS",
    "MG",
    "PA",
    "PB",
    "PR",
    "PE",
    "PI",
    "RJ",
    "RN",
    "RS",
    "RO",
    "RR",
    "SC",
    "SP",
    "SE",
    "TO",
}
SEARCH_VALUE_PATTERN = re.compile(r"[\w\sÀ-ÿ.,'()&/+ºª-]+", re.UNICODE)
SQL_INJECTION_PATTERN = re.compile(
    r"--|/\*|\*/|;|\bunion\s+select\b|\bdrop\s+table\b|"
    r"\binsert\s+into\b|\bdelete\s+from\b|\bupdate\s+\w+\s+set\b|"
    r"\balter\s+table\b|\bcreate\s+table\b|\btruncate\s+table\b|"
    r"\bpg_sleep\s*\(|\b(?:or|and)\b\s+['\"\d].*=",
    re.IGNORECASE,
)


@app.get("/health")
def health():
    return success_response({"status": "ok"}, "api disponivel")


def success_response(data, message, pagination=None):
    response = {
        "sucesso": True,
        "mensagem": message,
        "dados": data,
    }
    if pagination is not None:
        response["paginacao"] = pagination

    return jsonify(response), 200


def error_response(message, status_code):
    return (
        jsonify(
            {
                "sucesso": False,
                "mensagem": message,
                "dados": None,
            }
        ),
        status_code,
    )


@app.errorhandler(404)
def resource_not_found(_error):
    return error_response("recurso nao encontrado", 404)


@app.errorhandler(405)
def method_not_allowed(_error):
    return error_response("metodo nao permitido", 405)


@app.errorhandler(500)
def internal_server_error(_error):
    return error_response("erro interno do servidor", 500)


def serialize_servers(servers):
    return [
        {
            "id": id_, "nome": name, "cargo": role, "uf": state, "orgao": agency,
            "situacao": "aposentado" if source == "aposentados" else "ativo",
            "competencia": competence.isoformat()[:7],
            "valor_liquido": format(amount, ".2f") if amount is not None else None,
            "tipo_aposentadoria": retirement,
        }
        for id_, name, role, state, agency, source, competence, amount, retirement in servers
    ]


def normalize_search_value(parameter, value):
    normalized = " ".join(value.split())
    # Valida os trechos do nome sem remover os curingas do valor consultado.
    validation_value = (
        " ".join(normalized.replace("%", " ").split())
        if parameter == "similar"
        else normalized
    )

    if (
        not validation_value
        or validation_value in {"'", '"'}
        or SEARCH_VALUE_PATTERN.fullmatch(validation_value) is None
        or SQL_INJECTION_PATTERN.search(validation_value) is not None
    ):
        raise ValueError(f"parametro invalido: {parameter}")

    if parameter == "uf":
        if re.fullmatch(r"[A-Za-z]{2}", normalized) is None:
            raise ValueError("parametro invalido: uf")

        normalized = normalized.upper()
        if normalized not in VALID_UFS:
            raise ValueError("uf invalida")

        return normalized

    return normalized


def parse_positive_integer(parameter, default, maximum=None):
    raw_value = request.args.get(parameter)

    if raw_value is None:
        return default

    if re.fullmatch(r"[0-9]+", raw_value) is None:
        raise ValueError(f"parametro invalido: {parameter}")

    value = int(raw_value)
    if value < 1 or (maximum is not None and value > maximum):
        raise ValueError(f"parametro invalido: {parameter}")

    return value


def parse_competence(parameter):
    value = request.args.get(parameter)
    if value is None:
        return None
    if re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", value) is None or value.startswith("0000"):
        raise ValueError(f"parametro invalido: {parameter} (use AAAA-MM)")
    return date.fromisoformat(f"{value}-01")


def no_results_message(name, role, state, agency, similar):
    informed_filters = [
        value
        for value in (name, role, state, agency, similar)
        if value is not None
    ]

    if len(informed_filters) != 1:
        return "nenhum registro encontrado"
    if name is not None:
        return "nome nao encontrado"
    if role is not None:
        return "cargo nao encontrado"
    if state is not None:
        return "nenhum registro encontrado para a uf informada"
    if agency is not None:
        return "orgao nao encontrado"

    return "nenhum nome similar encontrado"


def limit_concurrent_requests(view):
    @wraps(view)
    def limited_view(*args, **kwargs):
        # Não cria fila de espera na API: sem vaga, devolve 429 imediatamente.
        if not search_slots.acquire(blocking=False):
            return error_response("limite de buscas simultaneas excedido", 429)

        try:
            return view(*args, **kwargs)
        finally:
            search_slots.release()

    return limited_view


def handle_search_timeout(view):
    @wraps(view)
    def timed_view(*args, **kwargs):
        try:
            return view(*args, **kwargs)
        except QueryCanceled:
            return error_response("tempo limite da consulta excedido", 504)

    return timed_view


@app.get("/api/servidores")
@limit_concurrent_requests
@handle_search_timeout
def search_servers():
    unknown_parameters = sorted(set(request.args) - ALLOWED_PARAMETERS)
    if unknown_parameters:
        return error_response(
            f"parametro desconhecido: {unknown_parameters[0]}", 400
        )

    try:
        name = (
            normalize_search_value("nome", request.args["nome"])
            if "nome" in request.args
            else None
        )
        role = (
            normalize_search_value("cargo", request.args["cargo"])
            if "cargo" in request.args
            else None
        )
        state = (
            normalize_search_value("uf", request.args["uf"])
            if "uf" in request.args
            else None
        )
        agency = (
            normalize_search_value("orgao", request.args["orgao"])
            if "orgao" in request.args
            else None
        )
        similar = (
            normalize_search_value("similar", request.args["similar"])
            if "similar" in request.args
            else None
        )

        situation = request.args.get("situacao")
        if situation is not None and situation not in SITUATION_SOURCES:
            raise ValueError("parametro invalido: situacao")
        start = parse_competence("competencia_de")
        end = parse_competence("competencia_ate")
        if start is not None and end is not None and start > end:
            raise ValueError("a competencia inicial deve ser anterior ou igual a final")
        monthly_filter = situation is not None or start is not None or end is not None

        if similar is None and "limit" in request.args:
            raise ValueError("parametro limit exige similar")

        if not monthly_filter and all(
            value is None
            for value in (name, role, state, agency, similar)
        ):
            raise ValueError("informe ao menos um filtro")

        similar_limit = (
            parse_positive_integer("limit", 100, maximum=100)
            if similar is not None
            else None
        )

        pagination_requested = monthly_filter or "page" in request.args or "page_size" in request.args
        if pagination_requested:
            page = parse_positive_integer("page", 1, maximum=2_147_483_647)
            page_size = parse_positive_integer("page_size", 100, maximum=100)
    except ValueError as error:
        return error_response(str(error), 400)

    # Use a mesma regra do PostgreSQL para normalizar o texto digitado e o da fonte.
    filters = (
        ("lower(servidor.nome) = lower(%s)", name),
        ("lower(cargo.descricao) = lower(%s)", role),
        ("servidor.uf_sigla = %s", state),
        ("lower(orgao.nome) = lower(%s)", agency),
        ("servidor.origem = %s", SITUATION_SOURCES.get(situation)),
    )
    # As colunas são fixas do código; a entrada do usuário vai nos parâmetros
    # %s do psycopg, nunca interpolada no texto SQL.
    conditions = []
    values = []

    for condition, value in filters:
        if value is not None:
            conditions.append(condition)
            values.append(value)

    if start is not None:
        conditions.append("servidor.competencia >= %s")
        values.append(start)
    if end is not None:
        conditions.append("servidor.competencia <= %s")
        values.append(end)

    wildcard_search = similar is not None and "%" in similar
    if similar is not None:
        # Com %, respeita o padrão informado; sem %, mantém a busca aproximada.
        conditions.append(
            "servidor.nome ILIKE %s" if wildcard_search else "servidor.nome %% %s"
        )
        values.append(similar)

    if not conditions:
        conditions.append("servidor.nome = %s")
        values.append(None)

    where_clause = " AND ".join(conditions)
    # O COUNT usa só os filtros; ORDER BY, LIMIT e OFFSET acrescentam parâmetros depois.
    where_values = tuple(values)
    order_clause = "servidor.id"
    if start is not None or end is not None:
        order_clause = "servidor.competencia DESC, servidor.id"
    limit_clause = ""
    offset_clause = ""

    if similar is not None and not wildcard_search:
        order_clause = "servidor.nome <-> %s, servidor.id"
        values.append(similar)
    total = None

    if pagination_requested:
        offset = (page - 1) * page_size
        cargo_join = "JOIN cargo ON cargo.id = servidor.cargo_id" if role is not None else ""
        orgao_join = "JOIN orgao ON orgao.id = servidor.orgao_id" if agency is not None else ""
        # Basta contar até o limite que a similaridade pode retornar.
        count_limit = "LIMIT %s" if similar_limit is not None else ""
        count_values = (*where_values, similar_limit) if count_limit else where_values

        with get_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    f"""
                    SELECT count(*)
                    FROM (
                        SELECT 1 FROM servidor
                        {cargo_join}
                        {orgao_join}
                        WHERE {where_clause}
                        {count_limit}
                    ) AS encontrados
                    """,
                    count_values,
                )
                total = cursor.fetchone()[0]

        if similar_limit is not None:
            total = min(total, similar_limit)

        # Arredonda para cima sem criar uma página extra quando a divisão é exata.
        total_pages = (total + page_size - 1) // page_size
        if (total == 0 and page > 1) or (
            total_pages > 0 and page > total_pages
        ):
            return error_response("pagina inexistente", 404)

        pagination = {
            "pagina": page,
            "tamanho_pagina": page_size,
            "total_registros": total,
            "total_paginas": total_pages,
        }

        if similar_limit is not None:
            # A última página não pode ultrapassar o limite global da similaridade.
            page_size = min(page_size, max(total - offset, 0))

        values.append(page_size)
        values.append(offset)
        limit_clause = "LIMIT %s"
        offset_clause = "OFFSET %s"
    elif similar_limit is not None:
        values.append(similar_limit)
        limit_clause = "LIMIT %s"

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                f"""
                SELECT servidor.id,
                       servidor.nome,
                       cargo.descricao,
                       servidor.uf_sigla,
                       orgao.nome,
                       servidor.origem,
                       servidor.competencia,
                       servidor.valor_liquido,
                       servidor.tipo_aposentadoria
                FROM servidor
                JOIN cargo ON cargo.id = servidor.cargo_id
                JOIN orgao ON orgao.id = servidor.orgao_id
                WHERE {where_clause}
                ORDER BY {order_clause}
                {limit_clause}
                {offset_clause}
                """,
                tuple(values),
            )
            servers = cursor.fetchall()

    data = serialize_servers(servers)

    if not data:
        return error_response(
            "nenhum registro encontrado" if monthly_filter else no_results_message(
                name,
                role,
                state,
                agency,
                similar,
            ),
            404,
        )

    message = (
        "registro encontrado"
        if len(data) == 1
        else "multiplos registros encontrados"
    )

    if pagination_requested:
        if total > 1:
            message = "multiplos registros encontrados"
        return success_response(data, message, pagination)

    return success_response(data, message)


if __name__ == "__main__":
    app.run()
