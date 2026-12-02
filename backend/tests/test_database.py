import os
import unittest
from unittest.mock import patch

from database import get_connection


class ConnectionTestCase(unittest.TestCase):
    @patch("database.psycopg.connect")
    def test_database_url_is_used_when_present(self, connect):
        # No Render, a string do Neon chega inteira e mantém o limite de tempo da API.
        with patch.dict(os.environ, {"DATABASE_URL": "postgresql://neon/banco?sslmode=require",
                                     "DB_STATEMENT_TIMEOUT_MS": "5000"}, clear=True):
            get_connection()
        connect.assert_called_once_with("postgresql://neon/banco?sslmode=require",
                                        options="-c statement_timeout=5000")

    @patch("database.psycopg.connect")
    def test_separate_variables_remain_supported(self, connect):
        env = {"DB_HOST": "db", "DB_PORT": "5432", "DB_NAME": "servidores",
               "DB_USER": "servidores", "DB_PASSWORD": "senha"}
        with patch.dict(os.environ, env, clear=True):
            get_connection()
        connect.assert_called_once_with(host="db", port="5432", dbname="servidores",
                                        user="servidores", password="senha",
                                        options="-c statement_timeout=2000")


if __name__ == "__main__":
    unittest.main()
