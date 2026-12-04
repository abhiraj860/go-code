# 20 · In-Memory File System — Review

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

## Classes

8. Core classes?  
   Node, File, Directory, EntryInfo, SearchCriterion, FileSystem.

9. Why both are Node?  
   Size, search, delete, move treat them same.

10. Where is a name stored?  
   Only as parent's map key.

11. Parent pointers?  
   None; normalize paths, walk from root.

## Methods

12. mkdir?  
   Creates missing parents; false if file in the way.

13. write false when?  
   Parent missing or path is a directory.

14. ls?  
   Sorted child names, or None.

15. size?  
   Computed: file length, directory sum.

16. mv?  
   One key move between parent dicts.

17. mv refused when?  
   Into itself, src missing, parent missing, dst exists.

## Patterns and Principles

18. Which patterns?  
   Composite, plus Strategy for search.

## Extensibility

19. Extension: search—how?  
   find(path, criterion) returns sorted matching file paths.

20. Criteria?  
   NameEndsWith, SizeAtLeast via matches(name, size).

21. Unknown path in find?  
   Returns empty list.

## Trade-offs and Failures

22. Slow size?  
   Cached size updated along path to root.

**Takeaway:** Composite nodes, name as parent key, computed size, no move into itself.
