import psycopg2
from psycopg2 import sql
from psycopg2.extras import DictCursor


def create_db(conn):
    with conn.cursor() as cur:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS clients (
                id SERIAL PRIMARY KEY,
                first_name VARCHAR(50) NOT NULL,
                last_name VARCHAR(50) NOT NULL,
                email VARCHAR(100) UNIQUE NOT NULL
            );
        """)
        
        cur.execute("""
            CREATE TABLE IF NOT EXISTS phones (
                id SERIAL PRIMARY KEY,
                client_id INTEGER NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
                phone VARCHAR(20) UNIQUE NOT NULL
            );
        """)
        
        conn.commit()


def add_client(conn, first_name, last_name, email, phones=None):
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO clients (first_name, last_name, email) VALUES (%s, %s, %s) RETURNING id",
            (first_name, last_name, email)
        )
        client_id = cur.fetchone()[0]
        
        if phones:
            for phone in phones:
                cur.execute(
                    "INSERT INTO phones (client_id, phone) VALUES (%s, %s)",
                    (client_id, phone)
                )
        
        conn.commit()


def add_phone(conn, client_id, phone):
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO phones (client_id, phone) VALUES (%s, %s)",
            (client_id, phone)
        )
        conn.commit()


def change_client(conn, client_id, first_name=None, last_name=None, email=None, phones=None):
    with conn.cursor() as cur:
        if first_name or last_name or email:
            updates = []
            params = []
            
            if first_name:
                updates.append("first_name = %s")
                params.append(first_name)
            
            if last_name:
                updates.append("last_name = %s")
                params.append(last_name)
            
            if email:
                updates.append("email = %s")
                params.append(email)
            
            params.append(client_id)
            query = sql.SQL("UPDATE clients SET {} WHERE id = %s").format(
                sql.SQL(", ").join(map(sql.SQL, updates))
            )
            cur.execute(query, params)
        
        if phones is not None:
            cur.execute("DELETE FROM phones WHERE client_id = %s", (client_id,))
            for phone in phones:
                cur.execute(
                    "INSERT INTO phones (client_id, phone) VALUES (%s, %s)",
                    (client_id, phone)
                )
        
        conn.commit()


def delete_phone(conn, client_id, phone):
    with conn.cursor() as cur:
        cur.execute(
            "DELETE FROM phones WHERE client_id = %s AND phone = %s",
            (client_id, phone)
        )
        conn.commit()


def delete_client(conn, client_id):
    with conn.cursor() as cur:
        cur.execute("DELETE FROM clients WHERE id = %s", (client_id,))
        conn.commit()


def find_client(conn, first_name=None, last_name=None, email=None, phone=None):
    with conn.cursor(cursor_factory=DictCursor) as cur:
        if phone:
            cur.execute("""
                SELECT c.id, c.first_name, c.last_name, c.email, p.phone
                FROM clients c
                JOIN phones p ON c.id = p.client_id
                WHERE p.phone = %s
            """, (phone,))
        else:
            conditions = []
            params = []
            
            if first_name:
                conditions.append("first_name = %s")
                params.append(first_name)
            
            if last_name:
                conditions.append("last_name = %s")
                params.append(last_name)
            
            if email:
                conditions.append("email = %s")
                params.append(email)
            
            if conditions:
                where_clause = " AND ".join(conditions)
                query = f"""
                    SELECT c.id, c.first_name, c.last_name, c.email,
                            array_agg(p.phone) as phones
                    FROM clients c
                    LEFT JOIN phones p ON c.id = p.client_id
                    WHERE {where_clause}
                    GROUP BY c.id
                """
                cur.execute(query, params)
            else:
                cur.execute("""
                    SELECT c.id, c.first_name, c.last_name, c.email,
                            array_agg(p.phone) as phones
                    FROM clients c
                    LEFT JOIN phones p ON c.id = p.client_id
                    GROUP BY c.id
                """)
        
        return cur.fetchall()


def main():
    with psycopg2.connect(
        host="localhost",
        database="python",
        user="postgres",
        password="",
        port="5432"
    ) as conn:
        create_db(conn)
        
        add_client(conn, "Иван", "Иванов", "ivan@example.com", ["+79161234567"])
        add_client(conn, "Петр", "Петров", "petr@example.com", ["+79169876543", "+74951234567"])
        add_client(conn, "Мария", "Сидорова", "maria@example.com")
        
        add_phone(conn, 3, "+79167778899")
        
        change_client(conn, 1, email="ivan.new@example.com", phones=["+79169999999"])
        
        delete_phone(conn, 3, "+79167778899")
        
        add_client(conn, "Тест", "Удаляемый", "test@delete.com", ["+79151112233"])
        delete_client(conn, 4)
        
        print("Поиск по имени 'Иван':")
        print(find_client(conn, first_name="Иван"))
        
        print("\nПоиск по email 'petr@example.com':")
        print(find_client(conn, email="petr@example.com"))
        
        print("\nПоиск по телефону '+79169876543':")
        print(find_client(conn, phone="+79169876543"))
        
        print("\nВсе клиенты:")
        print(find_client(conn))


if __name__ == "__main__":
    main()
