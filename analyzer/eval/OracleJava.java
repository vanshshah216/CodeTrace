import com.sun.source.tree.*;
import com.sun.source.util.*;
import java.nio.file.*;
import java.util.*;
import javax.lang.model.element.*;
import javax.tools.*;

/** Ask the Java compiler, an independent tool, where every call leads. Usage: java OracleJava.java <root> <out.json> */
public class OracleJava {
  public static void main(String[] args) throws Exception {
    Path root = Path.of(args[0]).toRealPath();
    List<Path> files;
    try (var all = Files.walk(root)) { files = all.filter(p -> p.toString().endsWith(".java")).toList(); }
    JavaCompiler compiler = ToolProvider.getSystemJavaCompiler();
    var manager = compiler.getStandardFileManager(d -> {}, null, null);
    var options = List.of("-proc:none", "--should-stop=ifError=FLOW", "-Xmaxerrs", "1");
    var task = (JavacTask) compiler.getTask(null, manager, d -> {}, options, null, manager.getJavaFileObjectsFromPaths(files));
    var units = new ArrayList<CompilationUnitTree>();
    task.parse().forEach(units::add);
    task.analyze();
    Trees trees = Trees.instance(task);
    SourcePositions positions = trees.getSourcePositions();
    StringJoiner out = new StringJoiner(",", "[", "]");
    for (var unit : units) {
      String file = relative(root, unit);
      new TreePathScanner<Void, Void>() {
        void record(Tree at, long position, String name, boolean constructor) {
          Element element = trees.getElement(new TreePath(getCurrentPath(), at));
          if (constructor && element != null) element = element.getEnclosingElement();
          String status = "unknown", target = "";
          if (element != null && element.asType().getKind() != javax.lang.model.type.TypeKind.ERROR) {
            TreePath home = trees.getPath(element);
            if (home == null) status = "external";
            else {
              status = "project";
              var source = home.getCompilationUnit();
              long start = positions.getStartPosition(source, home.getLeaf()), end = positions.getEndPosition(source, home.getLeaf());
              target = ",\"target\":\"%s\",\"target_line\":%d,\"target_end\":%d".formatted(
                  relative(root, source), source.getLineMap().getLineNumber(start), source.getLineMap().getLineNumber(end));
            }
          }
          out.add("{\"path\":\"%s\",\"line\":%d,\"name\":\"%s\",\"status\":\"%s\"%s}".formatted(
              file, unit.getLineMap().getLineNumber(position), name, status, target));
        }
        @Override public Void visitMethodInvocation(MethodInvocationTree node, Void v) {
          var select = node.getMethodSelect();
          String name = select instanceof MemberSelectTree m ? m.getIdentifier().toString() : select.toString();
          if (!name.equals("super") && !name.equals("this")) record(select, positions.getEndPosition(unit, select) - 1, name, false);
          return super.visitMethodInvocation(node, v);
        }
        @Override public Void visitNewClass(NewClassTree node, Void v) {
          var type = node.getIdentifier();
          String name = (type instanceof ParameterizedTypeTree p ? p.getType() : type).toString();
          Element element = trees.getElement(getCurrentPath());
          record(node.getIdentifier() instanceof ParameterizedTypeTree p ? p.getType() : type, positions.getStartPosition(unit, node), name, false);
          return super.visitNewClass(node, v);
        }
      }.scan(unit, null);
    }
    Files.writeString(Path.of(args[1]), out.toString());
  }

  static String relative(Path root, CompilationUnitTree unit) {
    return root.relativize(Path.of(unit.getSourceFile().toUri())).toString().replace('\\', '/');
  }
}
