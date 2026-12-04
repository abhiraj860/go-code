# Video Streaming Platform - YouTube — Review

## Key Takeaways to Remember

- **AP for video; CDNs reduce latency**.
- **Separate metadata (DB) from binaries (S3)**; upload via presigned URLs.
- **Adaptive bitrate via manifest (HLS)**; adapt on throughput and buffer.
- **Resumable uploads via S3 multipart upload ID + ETags**.
- **Progress writes: batch, buffer, collapse to latest per (user, video)**.

## Key Takeaways

### Requirements

1. **Q:** AP or CP for video streaming?
   A: AP; new uploads may not appear instantly, but the system must never go down.

2. **Q:** What affects streaming latency besides server speed?
   A: Network conditions and device types; hence CDNs near users.

3. **Q:** What numbers anchor scale estimation?
   A: Daily upload volume and average file size, e.g., 500 hours uploaded per minute.

### Core Entities

4. **Q:** Why separate VideoMetadata from Video?
   A: Binary goes to S3; metadata in a DB, served far more often.

### API

5. **Q:** Noun or verb paths for videos?
   A: Noun-based: POST /videos, GET /videos/{videoId}.

6. **Q:** How are large uploads split?
   A: POST metadata for a presigned URL; client PUTs file directly to S3.

7. **Q:** What is a presigned URL?
   A: Temporary pre-authenticated URL for direct blob upload without AWS credentials.

8. **Q:** What can a streaming endpoint return?
   A: Raw bytes, an HLS .m3u8 manifest, or a CDN redirect.

### High Level Design

9. **Q:** Should clients download videos directly from S3? (conflict)
   A: Takeaways: never; service streams chunks; My Answers: client streams/downloads from S3 URL.

10. **Q:** Why chunked delivery?
    A: Playback starts almost immediately instead of waiting for the full file.

11. **Q:** Why keep delivery logic server-side?
    A: Enables adaptive bitrate and access control.

12. **Q:** What routes appear in the design?
    A: GET /videos/{videoId} for playback; POST /presigned_url for upload.

### Deep Dives

13. **Q:** What is an HLS manifest?
    A: Table of contents listing segments at every resolution.

14. **Q:** How does the client adapt quality?
    A: Measures actual download throughput and playback buffer, not network type.

15. **Q:** When should the client step down quality?
    A: When a segment takes longer to download than its duration (2s segment in 3s).

16. **Q:** What makes S3 multipart resumable?
    A: The upload ID; query completed parts, upload only remaining ones.

17. **Q:** What are ETags used for?
    A: Submitted in the completion call so S3 assembles parts in order.

18. **Q:** Where is cross-device progress stored? (conflict)
    A: Takeaways: dedicated UserVideoProgress table; My Answers: Video Metadata DB under user profile.

19. **Q:** What fields does UserVideoProgress have?
    A: userId, videoId, lastPosition (seconds).

20. **Q:** When does the client write progress?
    A: Periodically as crash guard and on pause or exit.

21. **Q:** How is high progress write throughput handled? (conflict)
    A: Takeaways: batching, Kafka, Cassandra; My Answers: batching, Redis, aggregator to DynamoDB.

22. **Q:** Why can progress updates be collapsed?
    A: Only the latest position per (userId, videoId) matters.

## My Answers

### High Level Design

23. **Q:** How does upload work?
    A: Metadata to DB; presigned S3 URL; client uploads directly to S3.

24. **Q:** What is inefficient about the basic streaming flow?
    A: Client must download the full video.

### Deep Dives

25. **Q:** How does the processing pipeline prepare videos?
    A: Video Splitter segments; Transcoding creates multiple formats and bitrates.

26. **Q:** What resolutions are produced?
    A: 240p, 360p, 480p, 720p, 1080p.

27. **Q:** When does the client step up quality?
    A: Throughput supports higher bitrate and buffer holds at least 10–15 seconds.

28. **Q:** When does it step down?
    A: Buffer drops below 5 seconds or a segment download exceeds its playback time.

29. **Q:** Which protocols implement adaptive logic?
    A: DASH and HLS.

30. **Q:** What tracks uploaded chunks?
    A: Upload Monitor storing statuses in Video Metadata DB by upload ID.

31. **Q:** Which S3 API lists already-received parts?
    A: ListParts using the upload ID.

32. **Q:** What happens on duplicate part upload?
    A: S3 overwrites that part number; CompleteMultipartUpload uses the latest.

33. **Q:** How is client progress batching done?
    A: Send on significant change (~30s or 5% of length) or key events.

34. **Q:** How are progress writes buffered?
    A: Redis progress:{user_id}:{video_id} with 5-minute TTL.

35. **Q:** How often does the Progress Aggregator write?
    A: Every 30–60 seconds, latest position per pair.

36. **Q:** How much does aggregation reduce DB writes?
    A: 10–100x.

37. **Q:** How is the progress table partitioned?
    A: By user_id in DynamoDB.

38. **Q:** How is position read on another device?
    A: Redis first, then DynamoDB fallback.
