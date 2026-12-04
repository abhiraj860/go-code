# ChatGPT — Review

## Key Takeaways to Remember

- **TTFT is the key LLM latency metric**; stream tokens over SSE.
- **LLM systems are GPU-bound**; favor AP—a degraded response beats no response.
- **Continuous batching** refills finished slots mid-flight; static batching waits on the longest generation.
- **Dual-threshold batching**: run at max batch size OR max wait (~20ms), whichever first.
- **Fairness by token/compute cost, not request count**; degrade free tier first.
- **Control context cost** with rolling summaries plus prefix caching; LLMs are stateless.

## Key Takeaways

### Requirements

1. **Q:** What is the key latency metric for LLM systems?
   A: Time-to-first-token (TTFT).

2. **Q:** Why does TTFT matter more than full response time?
   A: LLMs stream tokens one by one; users perceive responsiveness by first-token arrival.

3. **Q:** How do you reduce perceived latency in LLM responses?
   A: Stream responses over SSE or WebSockets.

4. **Q:** What resource constrains LLM systems?
   A: GPUs, not CPU or network; they are expensive and limited.

5. **Q:** Name two strategies for efficient GPU utilization.
   A: Batching requests together and tiered queuing prioritizing paid over free users.

6. **Q:** Availability or consistency for AI serving systems?
   A: Availability; favor AP over CP.

7. **Q:** Why favor AP for AI serving?
   A: A stale model or degraded node response beats no response at all.

### Core Entities

8. **Q:** What are the three core entities of a ChatGPT-like system?
   A: User, Chat, and Message.

9. **Q:** How do the entities relate?
   A: User owns many Chats; each Chat contains many Messages.

10. **Q:** Why list few entities at first?
    A: Shows you understand the core domain before adding sessions, attachments, or metadata.

### API

11. **Q:** Cursor vs offset pagination for large, frequently updated data?
    A: Cursor; it avoids skipped or duplicated rows when data is inserted between requests.

12. **Q:** How does cursor pagination work?
    A: Return a cursor to the last item seen; next request fetches items after it.

13. **Q:** What resource pattern suits a chat API?
    A: Nested resources: GET /chats and GET /chats/{chatId}/messages.

14. **Q:** Why nest messages under chats?
    A: Groups resources logically and fetches a conversation's context without over-fetching.

### High Level Design

15. **Q:** Why keep your diagram in sync with your explanation?
    A: The whiteboard is your shared language; undrawn flows can't be verified at a glance.

16. **Q:** Why does the messages table need a role field?
    A: To tell user vs assistant turns when reconstructing history for the LLM.

17. **Q:** Why add updated_at or last_message_at to chats?
    A: To sort GET /chats by recent activity; otherwise there's no column to sort on.

18. **Q:** Are LLMs stateful between API calls?
    A: No; they are stateless with no memory between calls.

19. **Q:** How is conversation context carried?
    A: Fetch all prior messages in order and include them in every inference request.

### Deep Dives

20. **Q:** What is dual-threshold batching?
    A: Start execution when max batch size (e.g., 32) OR max wait timeout (e.g., 20ms) hits.

21. **Q:** Why is the timeout needed in batching?
    A: In sparse traffic, small requests would otherwise wait indefinitely for a full batch.

22. **Q:** Continuous vs static batching?
    A: Continuous slots new requests into GPU cycles mid-flight instead of waiting for whole batch.

23. **Q:** Which system uses continuous batching?
    A: vLLM.

24. **Q:** What is the rolling summary strategy?
    A: Keep recent turns verbatim; compress older context into a summary.

25. **Q:** Why use rolling summaries?
    A: Stops cost growing linearly with chat length while keeping recent details users notice.

26. **Q:** What does prefix caching avoid?
    A: Re-processing stable repeated sections like the system prompt every turn.

27. **Q:** How should tier fairness be measured?
    A: By estimated token or compute cost, not raw request count.

28. **Q:** Why is request-count quota insufficient?
    A: One long-context request can consume as much GPU as dozens of short ones.

## My Answers

### High Level Design

29. **Q:** What is the simple flow for a new chat prompt?
    A: Gateway → stateless Chat Service → Postgres chat/message rows → sync HTTP to Inference Service.

30. **Q:** Where are chats and messages stored?
    A: Postgres chats and messages tables.

31. **Q:** Why separate Chat Service from Inference Service?
    A: Chat tier is cheap and stateless; inference is GPU-bound and expensive; scale independently.

32. **Q:** How does GET /chats order results?
    A: By recent activity.

33. **Q:** Where is cursor pagination applied?
    A: On the message list, so long conversations don't load all at once.

34. **Q:** How is the LLM prompt built for an existing chat?
    A: Concatenate prior messages with roles, ordered by creation time, plus the new message.

35. **Q:** What are the caveats of sending the whole conversation?
    A: Breaks past the context window and gets expensive since input tokens are billed per call.

### Deep Dives

36. **Q:** What transport streams tokens to the browser?
    A: Server-Sent Events.

37. **Q:** Why SSE?
    A: Traffic is one-way, browser support is simple, UI renders from first token.

38. **Q:** How do tokens get from inference worker to the right web server?
    A: Workers publish to a pub/sub channel keyed by run id; owning server subscribes.

39. **Q:** Why use pub/sub between workers and web tier?
    A: Keeps web tier stateless and avoids sticky routing to a specific worker.

40. **Q:** How is cancellation handled?
    A: On stop or disconnect, publish a cancel signal so the worker stops burning GPU.

41. **Q:** What happens if a stream drops unexpectedly?
    A: The run fails cleanly and the client retries rather than hanging.

42. **Q:** Why does direct web-to-worker calling break down?
    A: GPUs become the bottleneck and traffic arrives in bursts.

43. **Q:** What sits in front of inference workers?
    A: A request queue; workers pull when they have capacity.

44. **Q:** What does the queue give you?
    A: A clean place for admission control; web servers don't manage GPU scheduling.

45. **Q:** What should happen when the queue gets too deep?
    A: Backpressure: reject, defer, or degrade requests rather than unbounded latency.

46. **Q:** Why is static batching wasteful for LLMs?
    A: Requests finish at very different times; batch waits for the longest generation.

47. **Q:** How does continuous batching work per step?
    A: One token step across active sequences; finished slots immediately refilled from the queue.

48. **Q:** Which inference servers use continuous batching?
    A: vLLM, TGI, and most modern inference servers.

49. **Q:** What caps max batch size?
    A: GPU memory, since each active sequence's KV cache lives on the GPU.

50. **Q:** Which phase benefits most from batching?
    A: The prefill phase—processing initial prompt tokens.

51. **Q:** How long may a request wait for a prefill batch? (conflict)
    A: Takeaways: max wait e.g. 20ms; My Answers: small ceiling, say 10–20ms.

52. **Q:** What is the batch size vs latency trade-off?
    A: Larger batch improves GPU use but each token takes slightly longer.

53. **Q:** What metric tunes max batch size?
    A: Observed p95 inter-token latency.

54. **Q:** Why bucket prefill by prompt length?
    A: So a 50-token prompt doesn't wait in a batch with a 4000-token prompt.

55. **Q:** What is the limitation of continuous batching?
    A: Harder capacity planning; throughput depends on generation-length distribution in flight.

56. **Q:** What signals should be monitored for continuous batching?
    A: GPU utilization, active batch size, time-in-prefill-queue, not just requests/sec.

57. **Q:** How do you stop heavy users monopolizing GPUs?
    A: Per-user quota on estimated token/compute cost; reject or delay when over budget.

58. **Q:** How do paid tiers get a better experience?
    A: Higher quotas, higher concurrency limits, or better queue priority.

59. **Q:** Who gets degraded first under overload?
    A: Free users are throttled, deferred, or downgraded first.

60. **Q:** What is the expensive context mistake?
    A: Sending the full conversation every turn forever, making turns slower and costlier.

61. **Q:** What is the prompt structure with rolling summary?
    A: System prompt, summary, recent turns, new user message.

62. **Q:** Name other cost levers beyond summary and prefix caching.
    A: Retrieve only relevant older facts, or limit extremely long chats for lower tiers.

63. **Q:** What is the core cost-optimization trade-off?
    A: Lower cost risks lower quality or forgetfulness; protect recent turns and key context.
