"""Точка входа: сбор данных из API, загрузка в PostgreSQL и демонстрация работы DBManager."""

from api_clients import NominatimClient, OpenSkyClient
from config import COUNTRIES, DB_CONFIG
from db_manager import DBManager


def main() -> None:
    """Основной сценарий выполнения программы."""
    nominatim = NominatimClient()
    opensky = OpenSkyClient()
    db = DBManager(DB_CONFIG)

    print("1. Создание таблиц в PostgreSQL...")
    db.create_tables()
    db.clear_tables()

    print("2. Сбор координат стран и загрузка данных о самолетах...")
    for country_name in COUNTRIES:
        country_data = nominatim.get_data(country_name)
        if not country_data:
            continue

        country_id = db.insert_country(country_data)
        aeroplanes = opensky.get_data(country_data)
        db.insert_aeroplanes(aeroplanes, country_id)
        print(f"   {country_name}: загружено {len(aeroplanes)} самолетов.")

    print("\n3. Количество самолетов по странам:")
    for country, count in db.get_countries_and_aeroplanes_count():
        print(f"   {country}: {count}")

    all_planes = db.get_all_aeroplanes()
    print(f"\n4. Всего самолетов в базе: {len(all_planes)}")

    avg_speed = db.get_avg_speed()
    print(f"\n5. Средняя скорость самолетов: {avg_speed} м/с")

    fast_planes = db.get_aeroplanes_with_higher_speed()
    print(f"\n6. Самолетов со скоростью выше средней: {len(fast_planes)}")
    for plane in fast_planes[:5]:
        print(f"   {plane}")

    keyword = "ACA"
    keyword_planes = db.get_aeroplanes_with_keyword(keyword)
    print(f"\n7. Самолеты с ключевым словом '{keyword}' в позывном ({len(keyword_planes)} шт.):")
    for plane in keyword_planes[:5]:
        print(f"   {plane}")


if __name__ == "__main__":
    main()
