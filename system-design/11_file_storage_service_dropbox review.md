# File Storage Service - Dropbox — Review

## Key Takeaways to Remember

- **Split blobs (S3) from metadata (DB)**.
- **Pre-signed URLs keep your servers out of the data path**.
- **S3 multipart**: parts 1–10000, ETags, upload ID; parallel and resumable.
- **Delta sync**: compare chunk-hash manifests and transfer only changed chunks.
- **last_modified + is_deleted** make change discovery efficient.
- **AP for uploads**; never trust client-provided user IDs.

## Key Takeaways

### Requirements

1. **Q:** Which consistency model suits file uploads?
   A: Eventual consistency; users tolerate short delays before files appear everywhere.

2. **Q:** AP or CP for file storage upload flows?
   A: AP; writes succeed during partial failures and replicas catch up later.

3. **Q:** What sync-time target is given?
   A: Low latency file sync under 1 minute.

### Core Entities

4. **Q:** Where do file binaries vs metadata go?
   A: Blobs to object storage like S3; metadata to a relational or NoSQL DB.

5. **Q:** Why split binary and metadata storage?
   A: Improves query performance and keeps the database lean.

6. **Q:** Why model Client separately from User?
   A: Each device tracks its own sync state, enabling per-device conflict and partial-sync handling.

### API

7. **Q:** How should GET /files?changed_since paginate?
   A: Cursor-based with limit and cursor params.

8. **Q:** Why cursor over offset pagination?
   A: Stays consistent when new records are added during traversal.

### High Level Design

9. **Q:** Should you trust a client-provided user ID? (conflict)
   A: Takeaways: never, derive from JWT/session; My Answers: client sends user ID on upload.

10. **Q:** Which two metadata fields make change discovery efficient?
    A: last_modified timestamp and a soft-delete marker like is_deleted.

11. **Q:** How are downloads served?
    A: Service returns a pre-signed URL; client downloads directly from S3.

12. **Q:** Why use pre-signed URLs?
    A: Keeps File Service out of data transfer, avoiding a bandwidth bottleneck.

13. **Q:** Sync Service vs File Service responsibilities?
    A: Sync Service finds changed file identifiers; File Service generates pre-signed URLs.

### Deep Dives

14. **Q:** What range are S3 multipart part numbers?
    A: 1 to 10000.

15. **Q:** What does S3 return per uploaded part?
    A: An ETag.

16. **Q:** How is the multipart session tracked?
    A: By the upload ID S3 returns on initiation.

17. **Q:** How does a client resume a multipart upload? (conflict)
    A: Takeaways: ListParts with upload ID; My Answers: compare chunk hashes stored in Metadata DB.

18. **Q:** Besides size limits, what does multipart enable?
    A: Parallel uploads of independent parts, dramatically reducing upload time.

19. **Q:** How many parts for 50GB at 5MB chunks?
    A: Roughly 10000 parts.

20. **Q:** How does delta sync work?
    A: Fetch remote chunk-hash manifest, compare with local hashes, upload only differing chunks.

21. **Q:** Where is the chunk manifest stored?
    A: Metadata service or database keyed by file ID, not S3.

## My Answers

### High Level Design

22. **Q:** Why does the simple upload flow fail for large files?
    A: Timeouts and network issues.

23. **Q:** What does the File Service check before generating a download URL?
    A: File's S3 location and permissions from the Metadata DB.

24. **Q:** Streaming through servers vs pre-signed URL?
    A: Streaming possible for small files; pre-signed scales better for large, concurrent downloads.

25. **Q:** How does the sync agent detect local edits?
    A: OS-specific file system events; queue the whole file for upload.

26. **Q:** How are conflicts handled in the simple design?
    A: Last write wins; version history could be added later.

27. **Q:** How does the agent discover remote changes?
    A: Polls Sync Service every few minutes with last-sync timestamp.

28. **Q:** What happens to server-deleted files?
    A: The agent removes them locally.

### Deep Dives

29. **Q:** How are 50GB files uploaded?
    A: S3 multipart upload with 5–10MB chunks via per-chunk pre-signed URLs.

30. **Q:** Why notify the service after each chunk?
    A: To track progress and handle failures.

31. **Q:** What completes the multipart upload?
    A: Client sends completion; service tells S3 to combine chunks.

32. **Q:** What retry and integrity mechanisms are used?
    A: Exponential backoff for retries and MD5 hashes for integrity.

33. **Q:** What is stored per chunk for resumability?
    A: MD5 hash, size, and order, tied to upload ID in Metadata DB.

34. **Q:** What case does hash comparison catch?
    A: Client thinks a chunk uploaded but it never reached S3.

35. **Q:** How is chunk integrity verified?
    A: Compare S3's returned checksum (MD5 ETag) to the client-calculated hash.

36. **Q:** How is sync bandwidth reduced?
    A: ~5MB chunk hashes; transfer only modified chunks.

37. **Q:** How is compression applied?
    A: Selectively by file type; skip already-compressed images/videos to save CPU.
