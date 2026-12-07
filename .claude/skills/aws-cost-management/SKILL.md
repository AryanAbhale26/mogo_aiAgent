---
name: aws-cost-management
description: Minimize and verify AWS costs for the portfolio environment.
---

# AWS Cost Management

- Treat cost as a design requirement. Verify current Free Tier/credit eligibility in the actual account before creating resources.
- Do not assume that two AWS accounts mean two eligible Free Tier allowances or that credits can be combined.
- Never create billable resources without explaining likely charges and receiving approval.
- Prefer one EC2 lab host and GitHub-hosted runners over a permanent CI server.
- Avoid EKS, NAT Gateway, RDS, load balancers, and always-on extra instances for this lab unless justified.
- Check EC2 instance type, region, EBS volume size/type, snapshots, public IPv4/Elastic IP, data transfer, and monitoring costs.
- Stop EC2 when not in use, while explaining that EBS and some associated resources may continue to incur charges.
- Set AWS Budgets and billing alerts where available; budgets notify but do not automatically cap spend.
- After each infrastructure phase, review Cost Explorer/Billing and list resources that can be stopped or deleted.
- Never delete resources or data as a cost-saving action without explicit approval.
