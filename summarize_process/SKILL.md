# SKILL: Summarize Process

## Description
This skill analyzes the current conversation transcript and generates a summary of the problem-solving process, design patterns, and key decisions. It's a way to ask the AI to reflect on its own work and document the "how" and "why".

## Trigger
- User invokes `/summarize_process`
- User asks "can you summarize how you did that?" or similar

## Workflow
1.  **Get Transcript**: Access the current conversation transcript.
2.  **Construct Prompt**: Create a prompt for a sub-agent, instructing it to analyze the transcript *only*. It should not attempt to access any live services. The prompt will ask the sub-agent to:
    -   Identify the initial problem or goal.
    -   Trace the steps taken (tools used, commands run, files edited).
    -   Explain the reasoning behind key decisions and pivots.
    -   Extract any generalizable patterns or lessons learned.
    -   Format the output as a clear, structured markdown document.
    -   Return **only the markdown content** as its final output.
3.  **Invoke Sub-agent**: Run the summarization task using a sub-agent.
4.  **Save Output**: Take the markdown text returned by the sub-agent and save it to a file in `/root/findings/process_summaries/`, named with the current date and a descriptive slug.
5.  **Notify User**: Inform the user that the summary has been created and provide the path to the file, explicitly confirming the file has been written to disk.

## Example Output (`/root/findings/process_summaries/2026-06-08_copycat-debug-pivot.md`)
```markdown
# Process Summary: CopyCat Debugging & Pivot

## Initial Problem
The `CopyCat` service was not correctly capturing and sending session data. Logs were either missing or empty.

## Investigation Steps
1.  **Initial Check**: Verified that log files were being created but were empty.
2.  **Enhanced Logging**: Modified `monitor.ts` in the `copycat` extension to add detailed `try...catch` blocks and `console.log` statements to trace the `start()` and `stop()` functions.
3.  **Identified 404 Error**: The new logging revealed the extension was receiving an HTTP 404 error when trying to upload the log to `freddyserver`.
4.  **Server-Side Debugging**:
    -   Inspected `freddyserver`'s code.
    -   Discovered that the `/api/copycat/ingest` route was defined in `copycat.go` but was never registered in `main.go`.
5.  **Fix**: Added `registerCopyCatRoutes(router)` to `main.go` to activate the endpoint.
6.  **Validation**: Restarted `freddyserver` and confirmed the endpoint was now active.

## The Pivot
After fixing the technical issue, we observed that the underlying approach of monitoring log files was fragile, especially when the IDE crashed. The user suggested a meta-level solution: instead of monitoring, ask the AI to summarize its own process directly.

## Key Lesson
When a technical solution becomes overly complex or brittle, consider a meta-level alternative that leverages the system's own capabilities. The "CC Freddy" pattern of summarizing and sending transcripts is a powerful, lightweight alternative to building a dedicated monitoring tool.
```
