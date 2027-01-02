from helpers import analyze


def operations(files):
    return [(o.action, o.target) for o in analyze(files).db_ops]


def test_django_orm():
    assert operations({
        "shop/models.py": "from django.db import models\nclass Order(models.Model):\n    total = models.IntegerField()\n",
        "shop/views.py": "from .models import Order\ndef view(request):\n    Order.objects.filter(total=1).first()\n"
                         "    Order.objects.create(total=2)\n",
    }) == [("read", "Order"), ("write", "Order")]


def test_pymongo():
    assert operations({"a.py": "from pymongo import MongoClient\nclient = MongoClient()\ndb = client.shop\n"
                               "def f():\n    db.orders.find_one({})\n    db.orders.insert_one({})\n"
                               "    db.orders.delete_many({})\n"}) == [
        ("read", "orders"), ("write", "orders"), ("delete", "orders")]


def test_sequelize():
    assert operations({
        "models.js": "const { Sequelize } = require('sequelize');\nconst sequelize = new Sequelize('x');\n"
                     "const Order = sequelize.define('Order', {});\nmodule.exports = { Order };",
        "a.js": "const { Order } = require('./models');\nasync function f() { await Order.findAll(); await Order.destroy({}); }",
    }) == [("read", "Order"), ("delete", "Order")]


def test_supabase_and_prisma():
    assert operations({"a.ts": "import { createClient } from '@supabase/supabase-js';\nimport { PrismaClient } from '@prisma/client';\n"
                               "const supabase = createClient('u', 'k');\nconst prisma = new PrismaClient();\n"
                               "async function f() { await supabase.from('orders').select('*'); await prisma.order.create({}); }"
                       })[-1] == ("write", "order")


def test_a_python_chain_over_several_lines_is_one_operation():
    project = analyze({
        "shop/models.py": "from django.db import models\nclass Order(models.Model):\n    total = models.IntegerField()\n",
        "shop/views.py": "from .models import Order\ndef view(request):\n    return (\n        Order.objects\n        .filter(total=1)\n        .first()\n    )\n",
    })
    assert [(o.action, o.target) for o in project.db_ops] == [("read", "Order")]
    assert project.db_ops[0].line in (5, 6)


def test_a_prisma_client_with_another_name():
    client = {"lib/db.ts": "import { PrismaClient } from '@prisma/client';\nexport const db = new PrismaClient();\n"}
    use = {"a.ts": "import { db } from './lib/db';\nexport async function f() { await db.post.create({}); await db.post.delete({}); }\n"}
    assert operations(client | use) == [("write", "post"), ("delete", "post")]
    assert operations(use) == []


def test_what_happens_to_a_table_of_supabase():
    assert operations({"a.ts": "async function f() {\n  await supabase.from('a').select('*').eq('x', 1);\n  await supabase.from('b').insert({}).select();\n"
                               "  await supabase\n    .from('c')\n    .delete().eq('x', 1);\n  await supabase.from('d').upsert({});\n}"}) == [
        ("read", "a"), ("write", "b"), ("delete", "c"), ("write", "d")]


def test_two_chains_in_one_line_are_not_mixed_up():
    line = "async function f() { await Promise.all([supabase.from('a').select('*'), supabase.from('b').%s]); }"
    assert operations({"a.ts": line % "insert({})"}) == [("query", "a"), ("query", "b")]
    assert operations({"a.ts": line % "select('x')"}) == [("read", "a"), ("read", "b")]


def test_the_usual_schema_is_not_part_of_the_name():
    assert operations({"a.py": "def f(c):\n    c.execute('INSERT INTO public.books VALUES (1)')\n    c.execute('SELECT * FROM books')\n"}) == [
        ("write", "books"), ("read", "books")]


SCHEMA = """import { pgTable, pgTableCreator, text } from 'drizzle-orm/pg-core';
export const users = pgTable('User', { id: text('id') });
const createTable = pgTableCreator((name) => `shop_${name}`);
export const posts = createTable('post', { id: text('id') });
export const names = ['users'];
"""


def test_drizzle():
    assert operations({
        "db/schema.ts": SCHEMA,
        "db/queries.ts": """import { drizzle } from 'drizzle-orm/postgres-js';
import { users, posts, names } from './schema';
import * as schema from './schema';
const db = drizzle('x', { schema });
export async function load(id) {
  await db.select().from(users).where(id).limit(1);
  await db.insert(posts).values({ id });
  await db.update(schema.users).set({ id });
  await db.delete(posts).where(id);
  await db.query.users.findFirst({});
}
export function other(list) {
  Array.from(names);
  list.delete(id);
  cache.query.names.findMany();
}
""",
    }) == [("read", "users"), ("write", "posts"), ("write", "users"), ("delete", "posts"), ("read", "users")]


def test_the_same_calls_without_drizzle_mean_nothing():
    assert operations({"a.ts": "const users = pgTable('User', {});\nfunction f(db) { db.insert(users); db.query.users.findMany(); }"}) == []
