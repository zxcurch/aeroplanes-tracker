"""Модуль для проектирования БД, загрузки данных и выполнения аналитических запросов."""

from typing import Any, Dict, List, Tuple
import psycopg2


class DBManager:
    """Класс для управления базой данных PostgreSQL с информацией о странах и самолетах."""

    def __init__(self, db_config: Dict[str, str]) -> None:
        """Инициализация подключения к базе данных PostgreSQL."""
        self.db_config = db_config

    def _get_connection(self) -> psycopg2.extensions.connection:
        """Создать и вернуть новое подключение к БД."""
        return psycopg2.connect(**self.db_config)

    def create_tables(self) -> None:
        """Создать таблицы countries и aeroplanes, если они еще не существуют."""
        queries = [
            """
            CREATE TABLE IF NOT EXISTS countries (
                country_id SERIAL PRIMARY KEY,
                name VARCHAR(100) UNIQUE NOT NULL,
                lamin FLOAT NOT NULL,
                lamax FLOAT NOT NULL,
                lomin FLOAT NOT NULL,
                lomax FLOAT NOT NULL
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS aeroplanes (
                aeroplane_id SERIAL PRIMARY KEY,
                icao24 VARCHAR(20) NOT NULL,
                callsign VARCHAR(50),
                origin_country VARCHAR(100),
                velocity FLOAT,
                baro_altitude FLOAT,
                country_id INTEGER REFERENCES countries(country_id) ON DELETE CASCADE
            );
            """,
        ]
        with self._get_connection() as conn:
            with conn.cursor() as cur:
                for query in queries:
                    cur.execute(query)
            conn.commit()

    def clear_tables(self) -> None:
        """Очистить таблицы перед повторным заполнением."""
        with self._get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("TRUNCATE TABLE aeroplanes, countries RESTART IDENTITY CASCADE;")
            conn.commit()

    def insert_country(self, country: Dict[str, Any]) -> int:
        """Сохранить страну в таблицу countries и вернуть её ID."""
        query = """
            INSERT INTO countries (name, lamin, lamax, lomin, lomax)
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (name) DO UPDATE SET
                lamin = EXCLUDED.lamin,
                lamax = EXCLUDED.lamax,
                lomin = EXCLUDED.lomin,
                lomax = EXCLUDED.lomax
            RETURNING country_id;
        """
        with self._get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    query,
                    (
                        country["name"],
                        country["lamin"],
                        country["lamax"],
                        country["lomin"],
                        country["lomax"],
                    ),
                )
                country_id = cur.fetchone()[0]
            conn.commit()
        return country_id

    def insert_aeroplanes(self, aeroplanes: List[Dict[str, Any]], country_id: int) -> None:
        """Сохранить список самолетов, находящихся в воздушном пространстве страны."""
        if not aeroplanes:
            return

        query = """
            INSERT INTO aeroplanes (icao24, callsign, origin_country, velocity, baro_altitude, country_id)
            VALUES (%s, %s, %s, %s, %s, %s);
        """
        records = [
            (
                plane["icao24"],
                plane["callsign"],
                plane["origin_country"],
                plane["velocity"],
                plane["baro_altitude"],
                country_id,
            )
            for plane in aeroplanes
        ]
        with self._get_connection() as conn:
            with conn.cursor() as cur:
                cur.executemany(query, records)
            conn.commit()

    def get_countries_and_aeroplanes_count(self) -> List[Tuple[str, int]]:
        """Получить список всех стран и количество самолетов в их воздушных пространствах."""
        query = """
            SELECT c.name, COUNT(a.aeroplane_id) AS aeroplanes_count
            FROM countries c
            LEFT JOIN aeroplanes a ON c.country_id = a.country_id
            GROUP BY c.country_id, c.name
            ORDER BY aeroplanes_count DESC;
        """
        with self._get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query)
                return cur.fetchall()

    def get_all_aeroplanes(self) -> List[Tuple[Any, ...]]:
        """Получить список всех воздушных судов из базы данных."""
        query = """
            SELECT a.icao24, a.callsign, a.origin_country, a.velocity, a.baro_altitude, c.name
            FROM aeroplanes a
            JOIN countries c ON a.country_id = c.country_id;
        """
        with self._get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query)
                return cur.fetchall()

    def get_avg_speed(self) -> float:
        """Получить среднюю скорость по всем самолетам в БД."""
        query = "SELECT ROUND(AVG(velocity)::numeric, 2) FROM aeroplanes WHERE velocity > 0;"
        with self._get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query)
                result = cur.fetchone()[0]
                return float(result) if result is not None else 0.0

    def get_aeroplanes_with_higher_speed(self) -> List[Tuple[Any, ...]]:
        """Получить список всех самолетов, у которых скорость выше средней."""
        query = """
            SELECT icao24, callsign, origin_country, velocity, baro_altitude
            FROM aeroplanes
            WHERE velocity > (SELECT AVG(velocity) FROM aeroplanes WHERE velocity > 0)
            ORDER BY velocity DESC;
        """
        with self._get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query)
                return cur.fetchall()

    def get_aeroplanes_with_keyword(self, keyword: str) -> List[Tuple[Any, ...]]:
        """Получить список всех самолетов, в позывном которых содержится переданное слово."""
        query = """
            SELECT icao24, callsign, origin_country, velocity, baro_altitude
            FROM aeroplanes
            WHERE callsign ILIKE %s;
        """
        with self._get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, (f"%{keyword}%",))
                return cur.fetchall()
