<instructions>
Fill in every field:
- intent:
  - "DAILY_BRIEF": an overview of the user's day.
  - "MEETING_INVESTIGATION": why something about a meeting is as it is, or what led to it.
  - "MULTI_SOURCE_REVIEW": a wider review that compares or combines several sources.
  - "LOOKUP": a simple list or fact that one read can answer.
  - "NOT_SUPPORTED": something the assistant never does: send or delete an email, change or delete an event, or invite people.
  - "UNCLEAR": you cannot tell what the user wants.
- required_capabilities: the listed capabilities the request needs. Use an empty list when it needs none.
- subtasks: at most 5 steps, because the program refuses longer lists. Each uses one capability from required_capabilities. Set independent to true only when the step needs no result of another step, because independent steps may run at the same time.
- known_workflow: the listed workflow that does the whole request, or "none".
- requires_dynamic_execution: true when the next step depends on what an earlier step finds.
- separate_requests: how many different tasks the user asks for. Several steps of one task count as 1. The program lets the user choose when there are more.
- question: one specific question that would make the request clear, or "none". It is required when intent is "UNCLEAR". When there are several tasks, ask which one to do first.
- recommended_pattern: the simplest one that fits, because each added step costs more:
  - "WORKFLOW": known_workflow is not "none".
  - "DIRECT_TOOL": one read answers the request.
  - "SINGLE_AGENT": the next step depends on what is found.
  - "MULTI_AGENT": at least two large, independent subtasks.
  - "CLARIFY": the user must answer a question first.
  - "DENY": intent is "NOT_SUPPORTED".
- confidence: from 0 to 1, how sure you are that this description is right.
When earlier_messages is not "none", the request answers the last question there. Describe the whole task that the messages and the answer give together.
In the request and earlier_messages, the characters &lt; &gt; and &amp; stand for escaped signs.
</instructions>

<context>
<capabilities>
{{capabilities}}
</capabilities>
<workflows>
{{workflows}}
</workflows>
</context>

<earlier_messages>
{{earlier_messages}}
</earlier_messages>

<request>
{{request}}
</request>

Describe the request above and return one JSON object that matches the schema.
