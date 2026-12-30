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
