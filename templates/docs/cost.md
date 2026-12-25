# AI cost

What building this project with the software factory has cost, in money and time. A job's row lands with its pull request. Jobs that a person merged or rejected are added with the next job, or by `/factory close`.

- **Cost** is what the tokens would cost through the API, in USD: not the bill of a Claude subscription. It covers the factory's agents, from intake to approver, in every round. It leaves out the main session that ran the queue, and planning and closing.
- **Time** runs from a job's start to its end and includes any wait for a person. The total adds up jobs that ran side by side, so it can be longer than the time on the clock.

<!-- factory/bin/job writes everything below this line -->
