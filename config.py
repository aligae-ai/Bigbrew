"""Choose which database the system uses. Only change DB_ENGINE."""

DB_ENGINE = "sqlite"        # "sqlite" -> use the bigbrew.db file
                            # "mysql"  -> use a MySQL server

MYSQL = {
    "host": "localhost",
    "port": 3306,
    "user": "root",
    "password": "",         # your MySQL password (XAMPP: usually empty)
    "database": "bigbrew",
}