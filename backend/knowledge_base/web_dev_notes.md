# Codazc Full-Stack Web Dev Notes

## HTML & CSS Box Model & Flexbox
Every HTML element is a rectangular box made of Content, Padding, Border, and Margin. Setting `box-sizing: border-box` ensures padding and border stay inside the declared width. Flexbox (`display: flex`) arranges items along a single main axis using `justify-content` and `align-items`, while CSS Grid handles two-dimensional row-and-column layouts.
Real-world example: A responsive navigation bar uses Flexbox (`justify-between items-center`), while a course catalog uses CSS Grid (`grid-cols-1 md:grid-cols-3`).

## JavaScript Closures & Event Loop
A closure happens when an inner function remembers variables from its outer lexical scope even after the outer function has returned. The JavaScript Event Loop keeps the UI non-blocking: synchronous code runs on the Call Stack, Promises resolve in the Microtask Queue, and `setTimeout` / `fetch` callbacks run via the Task Queue.
Real-world example: A private counter factory `createCounter()` or React hooks retaining state across renders relies on closures.

## React Hooks & Component State
`useState` stores local component data that triggers a re-render when updated, while `useEffect` synchronizes components with external systems (like `fetch()` API calls or event listeners). Never mutate state arrays/objects directly—always return a new copy so React detects the change.
Real-world example: A live search bar uses `useState` for the query string and `useEffect` to fetch matching courses whenever the query changes.

## REST APIs & FastAPI
REST APIs communicate over HTTP methods: `GET` (read), `POST` (create/submit), `PUT`/`PATCH` (update), and `DELETE` (remove), exchanging JSON payloads with status codes like `200`, `201`, `400`, `401`, `404`, and `500`. FastAPI uses Python type hints and Pydantic models to validate request bodies automatically and generate interactive `/docs`.
Real-world example: When you click "Send" in Codazc Workspace, `fetch("http://127.0.0.1:8000/chat", { method: "POST" })` sends JSON to FastAPI, which returns a structured JSON reply.

## SQL JOINs & Relational Databases
SQLite and PostgreSQL organize data into related tables using primary keys (`id`) and foreign keys (`user_email`). `INNER JOIN` returns rows matching in both tables, while `LEFT JOIN` keeps all rows from the left table even when the right table has no match.
Real-world example: Joining a `users` table with an `enrollments` table lets a dashboard show every student alongside the courses they enrolled in.
