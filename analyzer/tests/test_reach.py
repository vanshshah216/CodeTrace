"""`may` must never miss something that can really run: a wrong quiz option depends on it."""

import pytest

from codetrace.analyze import read_workspace
from codetrace.reach import Reach

HIDDEN = {
    "imported under another name": {"a.js": "import { save as store } from './b';\nexport function start() { store(); }"},
    "re-exported": {"a.js": "import { persist } from './index';\nexport function start() { persist(); }",
                    "index.js": "export { save as persist } from './b';"},
    "chosen from a table": {"a.js": "import { save } from './b';\nconst actions = { go: save };\nexport function start() { actions.go(); }"},
    "computed name": {"a.js": "import * as b from './b';\nexport function start(name) { b[name](); }"},
    "given as a property": {
        "a.jsx": "export function Form({ onDone }) { const start = () => onDone(); return <form onSubmit={start} />; }",
        "p.jsx": "import { save } from './b';\nimport { Form } from './a';\nexport function Page() { return <Form onDone={save} />; }"},
    "given through props": {
        "a.jsx": "export function Form(props) { const start = () => { props.onDone(); }; return <form onSubmit={start} />; }",
        "p.jsx": "import { save } from './b';\nimport { Form } from './a';\nexport function Page() { return <Form color=\"red\" onDone={() => save(1)} />; }"},
    "passed down twice": {
        "a.jsx": "export function Form({ onDone }) { const start = () => onDone(); return <form onSubmit={start} />; }",
        "m.jsx": "import { Form } from './a';\nexport function Middle({ finish }) { return <Form onDone={finish} />; }",
        "p.jsx": "import { save } from './b';\nimport { Middle } from './m';\nexport function Page() { return <Middle finish={save} />; }"},
    "through a context": {
        "a.jsx": "import { useApi } from './ctx';\nexport function Form() { const { go } = useApi(); const start = () => go(); return <a onClick={start} />; }",
        "ctx.jsx": "import { save } from './b';\nimport { createContext, useContext } from 'react';\nconst C = createContext();\nexport const useApi = () => useContext(C);\n"
                   "export const Provider = ({ children }) => <C.Provider value={{ go: save }}>{children}</C.Provider>;"},
    "a hook that is given a function": {
        "a.jsx": "import { useForm } from './h';\nimport { save } from './b';\nexport function Form() { const form = useForm(save); const start = () => form.submit(); return <a onClick={start} />; }",
        "h.js": "export function useForm(done) { const submit = () => done(); return { submit }; }"},
    "a parameter": {"a.js": "export function start(done) { done(); }", "p.js": "import { start } from './a';\nimport { save } from './b';\nstart(save);"},
    "set in the component": {
        "a.jsx": "import { save } from './b';\nimport { useMutation } from 'lib';\nexport function Form() {\n  const send = useMutation({\n    mutationFn: save,\n  });\n"
                 "  const start = () => send.mutate();\n  return <a onClick={start} />;\n}"},
    "a listener": {"a.js": "import { bus } from 'lib';\nexport function start() { bus.emit('saved'); }", "p.js": "import { save } from './b';\nimport { bus } from 'lib';\nbus.on('saved', save);"},
    "a saga": {"a.js": "export function start(dispatch) { dispatch({ type: 'SAVE' }); }",
               "saga.js": "import { takeEvery } from 'redux-saga/effects';\nimport { save } from './b';\nimport { start } from './a';\nexport function* root() { yield takeEvery('SAVE', save); }"},
    "a method of an object": {"a.js": "import { service } from './s';\nexport function start() { service.run(); }",
                              "s.js": "import { save } from './b';\nexport const service = { run: () => save() };"},
    "a class field": {"a.js": "import { save } from './b';\nclass A { constructor() { this.go = save; }\n  start() { this.go(); } }\nexport default A;"},
    "one of two": {"a.js": "import { save } from './b';\nimport { other } from 'lib';\nconst pick = Math.random() > 0.5 ? save : other;\nexport function start() { pick(); }"},
    "a wrapper": {"a.js": "import { save } from './b';\nconst once = (f) => () => f();\nexport const start = once(() => save());"},
    "stored by a constructor": {"a.js": "export class A { constructor(go) { this.go = go; }\n  start() { this.go(); } }",
                                "p.js": "import { A } from './a';\nimport { save } from './b';\nnew A(save).start();"},
    "a parameter named next": {"a.js": "export function start(next) { next(); }", "p.js": "import { start } from './a';\nimport { save } from './b';\nstart(save);"},
    "another name in a short object": {"a.js": "import { api } from './s';\nexport function start() { api.go(); }",
                                       "s.js": "import { save as go } from './b';\nexport const api = { go };"},
    "a library object in a field": {"a.js": "import { Job } from 'lib';\nimport { save } from './b';\nexport class A { constructor() { this.job = new Job(save); }\n  start() { this.job.launch(); } }"},
    "a library object in props": {
        "a.jsx": "export function Form(props) { const start = () => props.job.launch(); return <a onClick={start} />; }",
        "p.jsx": "import { save } from './b';\nimport { Job } from 'lib';\nimport { Form } from './a';\nexport function Page() { const job = new Job(save); return <Form job={job} />; }"},
    "spread props": {
        "a.jsx": "export function Form({ onDone }) { const start = () => onDone(); return <form onSubmit={start} />; }",
        "p.jsx": "import { save } from './b';\nimport { Form } from './a';\nexport function Page() { const all = { onDone: save }; return <Form {...all} />; }"},
    "an optional call": {"a.jsx": "export function Form(props) { const start = () => props.onDone?.(); return <form onSubmit={start} />; }",
                         "p.jsx": "import { save } from './b';\nimport { Form } from './a';\nexport const Page = () => <Form onDone={save} />;"},
    "a required module that is called": {"a.js": "exports.start = function start() { require('./d')(); };", "d.js": "const { save } = require('./b');\nmodule.exports = () => save();"},
    "a module that is loaded late": {"a.js": "export async function start() { const m = await import('./d'); m.default(); }", "d.js": "import { save } from './b';\nexport default function work() { save(); }"},
    "a module that is loaded late in brackets": {"a.js": "export async function start() { const go = (await import('./d')).default; go(); }", "d.js": "import { save } from './b';\nexport default function work() { save(); }"},
    "the default of a namespace": {"a.js": "import * as d from './d';\nexport function start() { d.default(); }", "d.js": "import { save } from './b';\nexport default function work() { save(); }"},
    "its own module's exports": {"a.js": "const { save } = require('./b');\nmodule.exports = { start() { module.exports.go(); }, go: save };"},
    "a promise": {"a.js": "import { save } from './b';\nexport function start() { return fetch('/x').then(save); }"},
    "assigned later": {"a.js": "import { save } from './b';\nlet go;\ngo = save;\nexport function start() { go(); }"},
}
PYTHON = {
    "imported under another name": "from b import save as store\ndef start():\n    store()\n",
    "getattr": "import b\ndef start(name):\n    getattr(b, name)()\n",
    "a table": "import b\nACTIONS = {'go': b.save}\ndef start(name):\n    ACTIONS[name]()\n",
    "a table read first": "import b\nACTIONS = {\n    'go': b.save,\n}\ndef start(name):\n    action = ACTIONS.get(name)\n    action()\n",
    "a field": "from b import save\nclass A:\n    def __init__(self):\n        self.go = save\n    def start(self):\n        self.go()\n",
    "a default argument": "from b import save\ndef start(go=save):\n    go()\n",
    "a keyword argument": "from b import save\nclass A:\n    def __init__(self, go):\n        self.go = go\n    def start(self):\n        self.go()\na = A(go=save)\n",
    "a subclass": "from b import save\nclass Base:\n    def start(self):\n        self.work()\nclass Child(Base):\n    def work(self):\n        save()\n",
    "a decorator": "from b import save\ndef logged(f):\n    def inner():\n        save()\n        return f()\n    return inner\n@logged\ndef start():\n    pass\n",
    "stored by a constructor": "from b import save\nclass A:\n    def __init__(self, go):\n        self.go = go\n    def start(self):\n        self.go()\na = A(save)\n",
    "a signal": "from b import save\nfrom blinker import signal\nsaved = signal('saved')\nsaved.connect(save)\ndef start():\n    saved.send()\n",
    "a partial": "from functools import partial\nfrom b import save\ngo = partial(save, 1)\ndef start():\n    go()\n",
    "a context manager": "from b import save\nclass Lock:\n    def __enter__(self):\n        save()\n    def __exit__(self, *a):\n        pass\ndef start():\n    with Lock():\n        pass\n",
    "a property": "from b import save\nclass A:\n    @property\n    def value(self):\n        return save()\n    def start(self):\n        return self.value\n",
    "a star import": "from b import *\ndef start():\n    save()\n",
}


def reaches(files: dict[str, str], name: str) -> bool:
    space = read_workspace({path: text.encode() for path, text in files.items()})
    reach = Reach(space)
    start = next(s for s in space.project.symbols if s.split(".")[-1] == "start" or s.endswith("::start"))
    save = next(s for s in space.project.symbols if s.endswith("::" + name))
    may = reach.may(start)
    return save in may.symbols or bool(may.opaque)


@pytest.mark.parametrize("trick", HIDDEN)
def test_hidden_calls_in_javascript_are_not_ruled_out(trick):
    assert reaches({"b.js": "export function save() {}", **HIDDEN[trick]}, "save")


@pytest.mark.parametrize("trick", PYTHON)
def test_hidden_calls_in_python_are_not_ruled_out(trick):
    assert reaches({"a.py": PYTHON[trick], "b.py": "def save():\n    pass\n"}, "save")


def test_hidden_calls_in_java_are_not_ruled_out():
    assert reaches({
        "p/A.java": "package p;\nclass A { Repo repo;\n  void start() { repo.go(); } }",
        "p/Repo.java": "package p;\ninterface Repo { void go(); }",
        "p/Real.java": "package p;\nclass Real implements Repo { Saver saver;\n  public void go() { saver.save(); } }",
        "p/Saver.java": "package p;\nclass Saver { void save() {} }",
    }, "Saver.save")


def test_unrelated_code_is_ruled_out():
    files = {
        "b.js": "export function save() {}\nexport function load() {}",
        "a.jsx": "import { load } from './b';\nimport { toast } from 'lib';\nexport function Form({ user }) {\n"
                 "  const start = async () => { const { data } = await load(user.id); toast.error(data.message); };\n"
                 "  return <button type=\"button\" onClick={start} disabled={false} />;\n}",
        "c.jsx": "import { save } from './b';\nexport const Other = () => <button type=\"button\" onClick={save} error={save} />;",
    }
    assert not reaches(files, "save")
    assert reaches(files, "load")


def test_files_are_not_joined_by_module_exports():
    files = {"b.js": "const save = () => {};\nconst load = () => {};\nmodule.exports = { save, load };",
             "a.js": "const { load } = require('./b');\nconst start = () => load();\nmodule.exports = { start };",
             "c.js": "const { save } = require('./b');\nconst other = () => save();\nmodule.exports = { other };"}
    assert not reaches(files, "save")
    assert reaches(files, "load")


def test_a_server_and_a_page_with_the_same_names_are_separate():
    files = {"server/a.js": "const { save } = require('./b');\nfunction start() { helper(); }\nfunction helper() {}",
             "server/b.js": "exports.save = function save() {};", "client/x.js": "export function helper() { remove(); }\nexport function remove() {}"}
    assert not reaches(files, "remove")
