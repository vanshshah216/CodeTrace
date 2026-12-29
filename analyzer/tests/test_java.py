from helpers import analyze, links, routes

from codetrace.flows import build_flows

SPRING = {
    "src/main/java/shop/web/OrderController.java": """
package shop.web;
import shop.service.OrderService;
@RestController
@RequestMapping("/api/orders")
public class OrderController {
  private final OrderService service;
  public OrderController(OrderService service) { this.service = service; }
  @GetMapping("/{id}")
  public Order one(@PathVariable Long id) { return service.find(id); }
  @RequestMapping(value = {"/", "/all"}, method = RequestMethod.POST)
  public void add(Order o) { service.find(1L, true); }
}
""",
    "src/main/java/shop/service/OrderService.java":
        "package shop.service;\npublic interface OrderService { Order find(Long id); Order find(Long id, boolean deep); }",
    "src/main/java/shop/service/OrderServiceImpl.java": """
package shop.service;
import shop.data.OrderRepository;
@Service
public class OrderServiceImpl implements OrderService {
  private OrderRepository repo;
  public Order find(Long id) { check(id); return repo.findById(id).orElseThrow(); }
  public Order find(Long id, boolean deep) { return repo.save(null); }
  private void check(Long id) {}
}
""",
    "src/main/java/shop/data/OrderRepository.java":
        "package shop.data;\npublic interface OrderRepository extends JpaRepository<Order, Long> {}",
}


def test_spring_through_interface_to_repository():
    project = analyze(SPRING)
    assert set(routes(project)) == {("GET", "/api/orders/{id}"), ("POST", "/api/orders"), ("POST", "/api/orders/all")}
    flow = next(f for f in build_flows(project) if f.route.method == "GET")
    names = [e.dst.split("::")[1] for e, _ in flow.steps]
    assert names == ["OrderService.find", "OrderServiceImpl.find", "OrderServiceImpl.check"]
    assert [(op.action, op.target) for op in flow.data] == [("read", "Order")]


def test_overloads_are_chosen_by_argument_count():
    project = analyze(SPRING)
    service = "src/main/java/shop/service/OrderService.java::OrderService.find#2"
    assert ("src/main/java/shop/web/OrderController.java::OrderController.add", service) in links(project)


def test_same_length_overloads_are_chosen_by_type_or_not_at_all():
    project = analyze({"A.java": """
class A {
  void get(String name) {}
  void get(Integer id) {}
  void a(Integer id) { get(id); }
  void b() { get("x"); }
  void c() { get(3); }
  void d(Object o) { get(o); }
}
"""})
    assert links(project, "calls") == {
        ("A.java::A.a", "A.java::A.get#2"), ("A.java::A.b", "A.java::A.get"), ("A.java::A.c", "A.java::A.get#2")}
    assert [u.caller for u in project.unresolved] == ["A.java::A.d"]


def test_spring_settings_can_put_a_path_in_front_of_every_route(tmp_path):
    from codetrace.analyze import open_workspace

    def patterns(**settings):
        for old in tmp_path.rglob("application*"):
            old.unlink()
        for name, text in {"src/main/java/A.java": '@RestController\n@RequestMapping("/users")\nclass A {\n  @GetMapping("/{id}") void one() {}\n}',
                           **{f"src/main/resources/{k.replace('__', '-')}.properties": v for k, v in settings.items()}}.items():
            (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
            (tmp_path / name).write_text(text, "utf-8")
        space = open_workspace(tmp_path)
        assert "secret" not in str(space.configs)
        return [(r.pattern, r.confidence) for r in space.project.routes]

    assert patterns(application="spring.datasource.password=secret") == [("/users/{id}", "exact")]
    assert patterns(application="server.servlet.context-path=/api\nx=secret") == [("/api/users/{id}", "exact")]
    assert patterns(application="", application__prod="server.servlet.context-path=/api") == [("/api/users/{id}", "likely")]
    assert patterns(application="server.servlet.context-path=${BASE}") == [("/${BASE}/users/{id}", "likely")]
