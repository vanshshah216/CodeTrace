import type { FileHead } from "./types.ts";

export type Folder = { name: string; path: string; folders: Folder[]; files: FileHead[] };

/** Files as folders. A folder that only holds one other folder is joined with it: `src/main/java`. */
export function tree(files: FileHead[]): Folder {
  const root: Folder = { name: "", path: "", folders: [], files: [] };
  for (const file of files) {
    let here = root;
    for (const name of file.path.split("/").slice(0, -1)) {
      const path = here.path ? `${here.path}/${name}` : name;
      let next = here.folders.find((folder) => folder.path === path);
      if (!next) {
        next = { name, path, folders: [], files: [] };
        here.folders.push(next);
      }
      here = next;
    }
    here.files.push(file);
  }
  const join = (folder: Folder): Folder => {
    const [only] = folder.folders;
    if (folder.name && only && folder.folders.length === 1 && !folder.files.length)
      return join({ ...only, name: `${folder.name}/${only.name}` });
    return { ...folder, folders: folder.folders.map(join) };
  };
  return join(root);
}
