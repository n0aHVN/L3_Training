<instructions>
Fill in every field:
- evidence_quote: the one sentence or phrase that best supports your answer. Choose it first, so that the other fields follow from it.
- status: "ok", or "cannot_extract" when the email has too little content to tell what it is about. With "cannot_extract", use "unknown" for every other value and false for announced, so that nothing looks like a finding.
- reason: one short sentence that explains the priority, so that the user can disagree with it.
- priority: "high" when the user must act today or somebody is blocked; "normal" when the user should act later; "low" when no action is needed. Judge what the email is about, not how urgent it claims to be, because senders often exaggerate.
- summary: at most two sentences, because the user reads many emails at once.
- action: the next step for the user, or "none" when nothing is needed.
- meeting: set announced to true only when the email announces, moves or proposes a meeting. Otherwise set it to false and use "unknown" for the other meeting fields.
  - date as YYYY-MM-DD, start_time and end_time as HH:MM in 24-hour time, because the program reads them.
  - end_time is "unknown" when it is not written, because the program asks the user about it.
  - time_zone is the zone named in the email, or the time_zone of the context when a time is given without a zone.
In the email, the characters &lt; &gt; and &amp; stand for escaped signs.
</instructions>

<context>
<received_at>{{received_at}}</received_at>
<time_zone>{{time_zone}}</time_zone>
</context>

<email>
<from>{{from}}</from>
<subject>{{subject}}</subject>
<body>
{{body}}
</body>
</email>

Analyse the email above and return one JSON object that matches the schema.
