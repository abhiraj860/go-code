# File Storage Service - Dropbox - Review

<!-- design-diagrams:start -->
<details>
<summary><b>Design diagram - Dropbox</b></summary>

![Dropbox design](../z_assets/designs/11_file_storage_service_dropbox/design.jpg)

</details>
<details>
<summary><b>Solution - Dropbox</b></summary>

![Dropbox solution](../z_assets/designs/11_file_storage_service_dropbox/solution.jpg)

**Diagram (full resolution):**

![Dropbox solution diagram](../z_assets/designs/11_file_storage_service_dropbox/solution-diagram.jpg)

</details>
<!-- design-diagrams:end -->

## Questions

### Requirements

1. Which consistency model suits file uploads?  
   Eventual consistency; users tolerate short delays before files appear everywhere.

2. AP or CP for file storage upload flows?  
   AP; writes succeed during partial failures and replicas catch up later.

3. What sync-time target is given?  
   Low latency file sync under 1 minute.

### Core Entities

4. Where do file binaries vs metadata go?  
   Blobs to object storage like S3; metadata to a relational or NoSQL DB.

5. Why split binary and metadata storage?  
   Improves query performance and keeps the database lean.

6. Why model Client separately from User?  
   Each device tracks its own sync state, enabling per-device conflict and partial-sync handling.

> **Key takeaway:** File uploads favor eventual consistency (AP) with sync under a minute; keep blobs in S3 and metadata in a DB, and model Client per device so each tracks its own sync state.

### API

7. How should GET /files?changed_since paginate?  
   Cursor-based with limit and cursor params.

8. Why cursor over offset pagination?  
   Stays consistent when new records are added during traversal.

### High Level Design

9. Should you trust a client-provided user ID? (conflict)  
   Takeaways: never, derive from JWT/session; My Answers: client sends user ID on upload.

10. Which two metadata fields make change discovery efficient?  
    last_modified timestamp and a soft-delete marker like is_deleted.

11. How are downloads served?  
    Service returns a pre-signed URL; client downloads directly from S3.

12. Why use pre-signed URLs?  
    Keeps File Service out of data transfer, avoiding a bandwidth bottleneck.

13. Sync Service vs File Service responsibilities?  
    Sync Service finds changed file identifiers; File Service generates pre-signed URLs.

> **Key takeaway:** Paginate change lists with cursors, never trust client-sent user ids, use last_modified + is_deleted for change discovery, and serve downloads via pre-signed URLs so the service stays out of the data path (Sync Service finds changes, File Service signs URLs).

### Deep Dives

14. What range are S3 multipart part numbers?  
    1 to 10000.

15. What does S3 return per uploaded part?  
    An ETag.

16. How is the multipart session tracked?  
    By the upload ID S3 returns on initiation.

17. How does a client resume a multipart upload? (conflict)  
    Takeaways: ListParts with upload ID; My Answers: compare chunk hashes stored in Metadata DB.

18. Besides size limits, what does multipart enable?  
    Parallel uploads of independent parts, dramatically reducing upload time.

19. How many parts for 50GB at 5MB chunks?  
    Roughly 10000 parts.

20. How does delta sync work?  
    Fetch remote chunk-hash manifest, compare with local hashes, upload only differing chunks.

21. Where is the chunk manifest stored?  
    Metadata service or database keyed by file ID, not S3.

> **Key takeaway:** S3 multipart uses upload ids, part numbers 1-10000 and per-part ETags, enabling resumable and parallel uploads (~10k parts for 50GB at 5MB); delta sync compares a chunk-hash manifest kept in the metadata DB and uploads only changed chunks.

## My Answers

### High Level Design

22. Why does the simple upload flow fail for large files?  
    Timeouts and network issues.

23. What does the File Service check before generating a download URL?  
    File's S3 location and permissions from the Metadata DB.

24. Streaming through servers vs pre-signed URL?  
    Streaming possible for small files; pre-signed scales better for large, concurrent downloads.

25. How does the sync agent detect local edits?  
    OS-specific file system events; queue the whole file for upload.

26. How are conflicts handled in the simple design?  
    Last write wins; version history could be added later.

27. How does the agent discover remote changes?  
    Polls Sync Service every few minutes with last-sync timestamp.

28. What happens to server-deleted files?  
    The agent removes them locally.

> **Key takeaway:** Simple uploads fail for large files; check location and permissions before signing download URLs; the sync agent watches OS file events, polls for remote changes, applies server deletes, and resolves conflicts last-write-wins.

### Deep Dives

29. How are 50GB files uploaded?  
    S3 multipart upload with 5–10MB chunks via per-chunk pre-signed URLs.

30. Why notify the service after each chunk?  
    To track progress and handle failures.

31. What completes the multipart upload?  
    Client sends completion; service tells S3 to combine chunks.

32. What retry and integrity mechanisms are used?  
    Exponential backoff for retries and MD5 hashes for integrity.

33. What is stored per chunk for resumability?  
    MD5 hash, size, and order, tied to upload ID in Metadata DB.

34. What case does hash comparison catch?  
    Client thinks a chunk uploaded but it never reached S3.

35. How is chunk integrity verified?  
    Compare S3's returned checksum (MD5 ETag) to the client-calculated hash.

36. How is sync bandwidth reduced?  
    ~5MB chunk hashes; transfer only modified chunks.

37. How is compression applied?  
    Selectively by file type; skip already-compressed images/videos to save CPU.

> **Key takeaway:** Upload 50GB files via multipart with per-chunk pre-signed URLs, progress notifications, a completion call, backoff retries and MD5 checks against ETags; store chunk hash/size/order for resumability, sync only modified chunks, and compress selectively by file type.
