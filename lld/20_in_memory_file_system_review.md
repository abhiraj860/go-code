# 20 · In-Memory File System - Review

## Requirements

1. Structure?  
   Tree under single root.

2. Operations?  
   Create, delete, rename, move files and directories.

3. Files vs directories?  
   Treated the same where possible.

4. File ops?  
   Read, write, append.

5. Paths?  
   Absolute and relative.

6. Search?  
   By name or extension.

7. Size?  
   Of file or whole directory.

8. Out of scope?  
   Permissions, links, persistence to disk.

> **Key takeaway:** Clarify a single-root tree, create/delete/rename/move for files and directories, read/write/append, absolute and relative paths, search, and size.

## Classes

9. Core classes?  
   Node, File, Directory, EntryInfo, SearchCriterion, FileSystem.

10. Why both are Node?  
   Size, search, delete, move treat them same.

11. Where is a name stored?  
   Only as parent's map key.

12. Parent pointers?  
   None; normalize paths, walk from root.

13. Key fields?  
   File(content); Directory(children: dict name -> Node); FileSystem(root, lock).

14. Relationships?  
   Directory has many Nodes (Files or Directories); Composite tree.

> **Key takeaway:** Composite: File and Directory are both Node; a name lives only as the parent's map key, no parent pointers, paths normalized and walked from root.

## Public API

15. FileSystem API?  
   mkdir(path); ls(path); write(path, data); append; read(path); rm(path); mv(src, dst); size(path); find(path, criterion).

## Methods

16. mkdir?  
   Creates missing parents; false if file in the way.

17. write false when?  
   Parent missing or path is a directory.

18. ls?  
   Sorted child names, or None.

19. size?  
   Computed: file length, directory sum.

20. mv?  
   One key move between parent dicts.

21. mv refused when?  
   Into itself, src missing, parent missing, dst exists.

22. rm?  
   Remove key from parent; refuse root; directory removes whole subtree.

23. Relative paths and ..?  
   cwd + path, then normalize: drop ., pop on .., never above root.

> **Key takeaway:** mkdir creates parents, ls returns sorted names, size is computed recursively, mv is one key move refused into itself or onto an existing target, rm refuses root, and .. never goes above root.

## Patterns and Principles

24. Which patterns?  
   Composite, plus Strategy for search.

25. SOLID shown?  
   LSP: File and Directory both Node; OCP: new search criterion.

## State and Flow

26. mv flow?  
   Normalize -> check not into itself -> find both parents -> move key.

## Concurrency

27. Concurrency?  
   One lock for tree changes (simple); finer: lock path top-down.

## Extensibility

28. Extension: search-how?  
   find(path, criterion) returns sorted matching file paths.

29. Criteria?  
   NameEndsWith, SizeAtLeast via matches(name, size).

30. Unknown path in find?  
   Returns empty list.

31. Permissions?  
   Node gets owner and mode; check on each op.

## Trade-offs and Failures

32. Slow size?  
   Cached size updated along path to root.

## Testing

33. What to test?  
   mv into own child refused; size of nested dirs; .. at root.

> **Key takeaway:** Composite + Strategy for search (LSP, OCP); mv normalizes and checks not-into-itself before moving the key; one tree lock is simplest, top-down path locking is finer; find returns sorted paths via criterion objects, permissions add owner/mode checks, cache sizes up the path if slow, and test mv into own child, nested sizes and .. at root.

**Takeaway:** Composite nodes, name as parent key, computed size, no move into itself.
