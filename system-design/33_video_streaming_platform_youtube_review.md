# Video Streaming Platform - YouTube - Review

<!-- design-diagrams:start -->
<details>
<summary><b>Design diagram - YouTube</b></summary>

![YouTube design](../z_assets/designs/33_video_streaming_platform_youtube/design.jpg)

</details>
<details>
<summary><b>Solution - YouTube</b></summary>

![YouTube solution](../z_assets/designs/33_video_streaming_platform_youtube/solution.jpg)

**Diagram (full resolution):**

![YouTube solution diagram](../z_assets/designs/33_video_streaming_platform_youtube/solution-diagram.jpg)

</details>
<!-- design-diagrams:end -->

## Questions

### Requirements

1. AP or CP for video streaming?  
   AP; new uploads may not appear instantly, but the system must never go down.

2. What affects streaming latency besides server speed?  
   Network conditions and device types; hence CDNs near users.

3. What numbers anchor scale estimation?  
   Daily upload volume and average file size, e.g., 500 hours uploaded per minute.

### Core Entities

4. Why separate VideoMetadata from Video?  
   Binary goes to S3; metadata in a DB, served far more often.

### API

5. Noun or verb paths for videos?  
   Noun-based: POST /videos, GET /videos/{videoId}.

6. How are large uploads split?  
   POST metadata for a presigned URL; client PUTs file directly to S3.

7. What is a presigned URL?  
   Temporary pre-authenticated URL for direct blob upload without AWS credentials.

8. What can a streaming endpoint return?  
   Raw bytes, an HLS .m3u8 manifest, or a CDN redirect.

> **Key takeaway:** Video streaming favors AP with CDNs near users; anchor scale on upload volume and file size; split VideoMetadata (DB) from binaries (S3); use noun paths and presigned URLs for direct S3 uploads; stream via bytes, HLS manifests or CDN redirects.

### High Level Design

9. Should clients download videos directly from S3? (conflict)  
   Takeaways: never; service streams chunks; My Answers: client streams/downloads from S3 URL.

10. Why chunked delivery?  
    Playback starts almost immediately instead of waiting for the full file.

11. Why keep delivery logic server-side?  
    Enables adaptive bitrate and access control.

12. What routes appear in the design?  
    GET /videos/{videoId} for playback; POST /presigned_url for upload.

### Deep Dives

13. What is an HLS manifest?  
    Table of contents listing segments at every resolution.

14. How does the client adapt quality?  
    Measures actual download throughput and playback buffer, not network type.

15. When should the client step down quality?  
    When a segment takes longer to download than its duration (2s segment in 3s).

16. What makes S3 multipart resumable?  
    The upload ID; query completed parts, upload only remaining ones.

17. What are ETags used for?  
    Submitted in the completion call so S3 assembles parts in order.

18. Where is cross-device progress stored? (conflict)  
    Takeaways: dedicated UserVideoProgress table; My Answers: Video Metadata DB under user profile.

19. What fields does UserVideoProgress have?  
    userId, videoId, lastPosition (seconds).

20. When does the client write progress?  
    Periodically as crash guard and on pause or exit.

21. How is high progress write throughput handled? (conflict)  
    Takeaways: batching, Kafka, Cassandra; My Answers: batching, Redis, aggregator to DynamoDB.

22. Why can progress updates be collapsed?  
    Only the latest position per (userId, videoId) matters.

> **Key takeaway:** Deliver in chunks so playback starts immediately, with HLS manifests listing segments per resolution; clients adapt bitrate from measured throughput and buffer; resume multipart uploads via upload id and ETags; store progress in a dedicated (userId, videoId, lastPosition) table, written periodically and collapsed to the latest.

## My Answers

### High Level Design

23. How does upload work?  
    Metadata to DB; presigned S3 URL; client uploads directly to S3.

24. What is inefficient about the basic streaming flow?  
    Client must download the full video.

### Deep Dives

25. How does the processing pipeline prepare videos?  
    Video Splitter segments; Transcoding creates multiple formats and bitrates.

26. What resolutions are produced?  
    240p, 360p, 480p, 720p, 1080p.

27. When does the client step up quality?  
    Throughput supports higher bitrate and buffer holds at least 10–15 seconds.

28. When does it step down?  
    Buffer drops below 5 seconds or a segment download exceeds its playback time.

29. Which protocols implement adaptive logic?  
    DASH and HLS.

30. What tracks uploaded chunks?  
    Upload Monitor storing statuses in Video Metadata DB by upload ID.

31. Which S3 API lists already-received parts?  
    ListParts using the upload ID.

> **Key takeaway:** Upload metadata then file via presigned URL; the basic full-download flow is inefficient, so split and transcode into multiple resolutions; step up when throughput and a 10-15s buffer allow, down below 5s (DASH/HLS); track chunks via an Upload Monitor and S3 ListParts.

32. What happens on duplicate part upload?  
    S3 overwrites that part number; CompleteMultipartUpload uses the latest.

33. How is client progress batching done?  
    Send on significant change (~30s or 5% of length) or key events.

34. How are progress writes buffered?  
    Redis progress:{user_id}:{video_id} with 5-minute TTL.

35. How often does the Progress Aggregator write?  
    Every 30–60 seconds, latest position per pair.

36. How much does aggregation reduce DB writes?  
    10–100x.

37. How is the progress table partitioned?  
    By user_id in DynamoDB.

38. How is position read on another device?  
    Redis first, then DynamoDB fallback.

> **Key takeaway:** Duplicate parts simply overwrite, batch client progress on significant changes, buffer it in Redis with TTL and aggregate every 30-60s into DynamoDB partitioned by user (10-100x fewer writes), and read Redis first then DynamoDB.
