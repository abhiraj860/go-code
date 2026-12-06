# ChatGPT - Review

<!-- design-diagrams:start -->
<details>
<summary><b>Design diagram - ChatGPT</b></summary>

![ChatGPT design](../z_assets/designs/02_chatgpt/design.jpg)

</details>
<details>
<summary><b>Solution - ChatGPT</b></summary>

![ChatGPT solution](../z_assets/designs/02_chatgpt/solution.jpg)

**Diagram (full resolution):**

![ChatGPT solution diagram](../z_assets/designs/02_chatgpt/solution-diagram.jpg)

</details>
<!-- design-diagrams:end -->

## Questions

### Requirements

1. What is the key latency metric for LLM systems?  
   Time-to-first-token (TTFT).

2. Why does TTFT matter more than full response time?  
   LLMs stream tokens one by one; users perceive responsiveness by first-token arrival.

3. How do you reduce perceived latency in LLM responses?  
   Stream responses over SSE or WebSockets.

4. What resource constrains LLM systems?  
   GPUs, not CPU or network; they are expensive and limited.

5. Name two strategies for efficient GPU utilization.  
   Batching requests together and tiered queuing prioritizing paid over free users.

6. Availability or consistency for AI serving systems?  
   Availability; favor AP over CP.

7. Why favor AP for AI serving?  
   A stale model or degraded node response beats no response at all.

> **Key takeaway:** TTFT is the key latency metric so stream over SSE; GPUs are the scarce resource (batching, tiered queues); favor availability over consistency because a degraded answer beats none.

### Core Entities

8. What are the three core entities of a ChatGPT-like system?  
   User, Chat, and Message.

9. How do the entities relate?  
   User owns many Chats; each Chat contains many Messages.

10. Why list few entities at first?  
    Shows you understand the core domain before adding sessions, attachments, or metadata.

### API

11. Cursor vs offset pagination for large, frequently updated data?  
    Cursor; it avoids skipped or duplicated rows when data is inserted between requests.

12. How does cursor pagination work?  
    Return a cursor to the last item seen; next request fetches items after it.

13. What resource pattern suits a chat API?  
    Nested resources: GET /chats and GET /chats/{chatId}/messages.

14. Why nest messages under chats?  
    Groups resources logically and fetches a conversation's context without over-fetching.

> **Key takeaway:** Core entities are User, Chat and Message; use cursor pagination for frequently updated lists and nested resources like /chats/{chatId}/messages.

### High Level Design

15. Why keep your diagram in sync with your explanation?  
    The whiteboard is your shared language; undrawn flows can't be verified at a glance.

16. Why does the messages table need a role field?  
    To tell user vs assistant turns when reconstructing history for the LLM.

17. Why add updated_at or last_message_at to chats?  
    To sort GET /chats by recent activity; otherwise there's no column to sort on.

18. Are LLMs stateful between API calls?  
    No; they are stateless with no memory between calls.

19. How is conversation context carried?  
    Fetch all prior messages in order and include them in every inference request.

### Deep Dives

20. What is dual-threshold batching?  
    Start execution when max batch size (e.g., 32) OR max wait timeout (e.g., 20ms) hits.

21. Why is the timeout needed in batching?  
    In sparse traffic, small requests would otherwise wait indefinitely for a full batch.

22. Continuous vs static batching?  
    Continuous slots new requests into GPU cycles mid-flight instead of waiting for whole batch.

23. Which system uses continuous batching?  
    vLLM.

24. What is the rolling summary strategy?  
    Keep recent turns verbatim; compress older context into a summary.

25. Why use rolling summaries?  
    Stops cost growing linearly with chat length while keeping recent details users notice.

26. What does prefix caching avoid?  
    Re-processing stable repeated sections like the system prompt every turn.

27. How should tier fairness be measured?  
    By estimated token or compute cost, not raw request count.

28. Why is request-count quota insufficient?  
    One long-context request can consume as much GPU as dozens of short ones.

> **Key takeaway:** LLMs are stateless so every request carries prior messages (role field, last_message_at for sorting); batch on size OR timeout, prefer continuous batching (vLLM), cut cost with rolling summaries and prefix caching, and meter fairness by token cost not request count.

## My Answers

### High Level Design

29. What is the simple flow for a new chat prompt?  
    Gateway → stateless Chat Service → Postgres chat/message rows → sync HTTP to Inference Service.

30. Where are chats and messages stored?  
    Postgres chats and messages tables.

31. Why separate Chat Service from Inference Service?  
    Chat tier is cheap and stateless; inference is GPU-bound and expensive; scale independently.

32. How does GET /chats order results?  
    By recent activity.

33. Where is cursor pagination applied?  
    On the message list, so long conversations don't load all at once.

34. How is the LLM prompt built for an existing chat?  
    Concatenate prior messages with roles, ordered by creation time, plus the new message.

35. What are the caveats of sending the whole conversation?  
    Breaks past the context window and gets expensive since input tokens are billed per call.

> **Key takeaway:** Keep a stateless Chat Service over Postgres separate from the GPU-bound Inference Service so each scales independently; building the prompt from the whole history eventually blows the context window and cost.

### Deep Dives

36. What transport streams tokens to the browser?  
    Server-Sent Events.

37. Why SSE?  
    Traffic is one-way, browser support is simple, UI renders from first token.

38. How do tokens get from inference worker to the right web server?  
    Workers publish to a pub/sub channel keyed by run id; owning server subscribes.

39. Why use pub/sub between workers and web tier?  
    Keeps web tier stateless and avoids sticky routing to a specific worker.

40. How is cancellation handled?  
    On stop or disconnect, publish a cancel signal so the worker stops burning GPU.

41. What happens if a stream drops unexpectedly?  
    The run fails cleanly and the client retries rather than hanging.

42. Why does direct web-to-worker calling break down?  
    GPUs become the bottleneck and traffic arrives in bursts.

43. What sits in front of inference workers?  
    A request queue; workers pull when they have capacity.

44. What does the queue give you?  
    A clean place for admission control; web servers don't manage GPU scheduling.

45. What should happen when the queue gets too deep?  
    Backpressure: reject, defer, or degrade requests rather than unbounded latency.

> **Key takeaway:** Stream tokens via SSE with workers publishing to pub/sub keyed by run id so the web tier stays stateless; propagate cancel signals, fail dropped streams cleanly, and put a request queue in front of GPUs for admission control and backpressure.

46. Why is static batching wasteful for LLMs?  
    Requests finish at very different times; batch waits for the longest generation.

47. How does continuous batching work per step?  
    One token step across active sequences; finished slots immediately refilled from the queue.

48. Which inference servers use continuous batching?  
    vLLM, TGI, and most modern inference servers.

49. What caps max batch size?  
    GPU memory, since each active sequence's KV cache lives on the GPU.

50. Which phase benefits most from batching?  
    The prefill phase-processing initial prompt tokens.

51. How long may a request wait for a prefill batch? (conflict)  
    Takeaways: max wait e.g. 20ms; My Answers: small ceiling, say 10–20ms.

52. What is the batch size vs latency trade-off?  
    Larger batch improves GPU use but each token takes slightly longer.

53. What metric tunes max batch size?  
    Observed p95 inter-token latency.

54. Why bucket prefill by prompt length?  
    So a 50-token prompt doesn't wait in a batch with a 4000-token prompt.

55. What is the limitation of continuous batching?  
    Harder capacity planning; throughput depends on generation-length distribution in flight.

> **Key takeaway:** Continuous batching refills finished slots each token step; batch size is capped by KV cache GPU memory and tuned on p95 inter-token latency; bucket prefill by prompt length, wait only ~10-20ms, and accept harder capacity planning.

56. What signals should be monitored for continuous batching?  
    GPU utilization, active batch size, time-in-prefill-queue, not just requests/sec.

57. How do you stop heavy users monopolizing GPUs?  
    Per-user quota on estimated token/compute cost; reject or delay when over budget.

58. How do paid tiers get a better experience?  
    Higher quotas, higher concurrency limits, or better queue priority.

59. Who gets degraded first under overload?  
    Free users are throttled, deferred, or downgraded first.

60. What is the expensive context mistake?  
    Sending the full conversation every turn forever, making turns slower and costlier.

61. What is the prompt structure with rolling summary?  
    System prompt, summary, recent turns, new user message.

62. Name other cost levers beyond summary and prefix caching.  
    Retrieve only relevant older facts, or limit extremely long chats for lower tiers.

63. What is the core cost-optimization trade-off?  
    Lower cost risks lower quality or forgetfulness; protect recent turns and key context.

> **Key takeaway:** Monitor GPU utilization, active batch size and prefill queue time; enforce per-user token-cost quotas, give paid tiers priority and degrade free users first; prompt = system + summary + recent turns + new message, trading cost against forgetfulness.
