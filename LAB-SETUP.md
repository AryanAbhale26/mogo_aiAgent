# Mogo Lab: Build, Use and Tear Down

Step-by-step commands to build the Mogo Kubernetes lab on AWS from nothing,
open Argo CD and Grafana, and delete everything afterwards.

- **Where to run:** every command is **Windows PowerShell**, run from the
  **repository root** (`E:\p2`) unless a step says otherwise.
- **What you get:** one Ubuntu EC2 server running a one-node kind Kubernetes
  cluster with Traefik, Argo CD, Prometheus, Grafana and the Mogo app.
- **What it is not:** this is a single-server learning lab. There is no high
  availability: if the server goes down, everything on it goes down.

---

## Contents

1. [What you need first](#1-what-you-need-first)
2. [Create the server (Terraform)](#2-create-the-server-terraform)
3. [Install everything on it (Ansible)](#3-install-everything-on-it-ansible)
4. [Add Mogo's secret settings](#4-add-mogos-secret-settings)
5. [Let Argo CD read the private repo (deploy key)](#5-let-argo-cd-read-the-private-repo-deploy-key)
6. [Deploy Mogo with Argo CD](#6-deploy-mogo-with-argo-cd)
7. [Open Argo CD and Grafana (SSH tunnel)](#7-open-argo-cd-and-grafana-ssh-tunnel)
8. [Get the passwords](#8-get-the-passwords)
9. [Pause the lab (save money)](#9-pause-the-lab-save-money)
10. [Delete everything](#10-delete-everything)
11. [Quick reference](#11-quick-reference)
12. [Troubleshooting](#12-troubleshooting)

---

## 1. What you need first

Installed on your laptop:

| Tool | Check it works |
|---|---|
| AWS CLI, logged in to the right account | `aws sts get-caller-identity` |
| Terraform | `terraform version` |
| Docker Desktop (runs Ansible in a container) | `docker version` |
| GitHub CLI, logged in | `gh auth status` |
| OpenSSH client (built into Windows) | `ssh -V` |

Files and accounts:

- **EC2 key pair** named in `terraform.tfvars` (`key_name`), with its private
  key saved at `$HOME\.ssh\Practice.pem`. Ansible and every SSH command here use
  this key.
- **`.env`** in the repository root, filled in from `.env.example` (Gemini,
  Pinecone, Tavily, MongoDB Atlas, JWT secret). It is git-ignored: never commit it.
- **MongoDB Atlas** access (you will allow the server's IP in step 3).

Build the Ansible container image once (it holds Ansible, so Windows doesn't need it):

```powershell
docker build -t mogo-ansible infrastructure\ansible
```

---

## 2. Create the server (Terraform)

**First time only:** create your settings file from the example and fill it in.

```powershell
Copy-Item infrastructure\terraform\environments\lab\terraform.tfvars.example infrastructure\terraform\environments\lab\terraform.tfvars
```

In `terraform.tfvars` set:

- `allowed_ssh_cidr`: your public IP with `/32`. Find your IP with
  `(Invoke-RestMethod https://checkip.amazonaws.com).Trim()`.
- `key_name`: the name of your EC2 key pair.

Then create the server. `-chdir` tells Terraform which folder holds the lab's
files, so you can stay in the repository root.

```powershell
terraform -chdir=infrastructure/terraform/environments/lab init
terraform -chdir=infrastructure/terraform/environments/lab plan -out lab.tfplan
terraform -chdir=infrastructure/terraform/environments/lab apply lab.tfplan
```

- `init` downloads the AWS plugin and connects to the shared state in S3
  (`mogo-tfstate-209308108494`).
- `plan` shows what will be created, without creating it. Read it.
- `apply` creates it. This is the step that starts costing money.

It creates 12 resources: a VPC (private network), subnet, internet gateway,
route table, firewall (security group) and the EC2 server (`m7i-flex.large`,
30 GB disk).

**Firewall rules:**

| Port | Open to |
|---|---|
| 22 (SSH) | Only `allowed_ssh_cidr` (you) |
| 80 / 443 (website) | Everyone, so the Mogo site is public |

Argo CD, Grafana and Prometheus are **not** opened. You reach them through an
SSH tunnel (step 7).

---

## 3. Install everything on it (Ansible)

**a. Point Ansible at the server.** This starts the server if it is stopped and
writes its current public IP into `infrastructure\ansible\inventory\lab.ini`.

```powershell
.\infrastructure\ansible\start-lab.ps1
```

It prints the IP: `Server i-... is running at <SERVER_IP>`. **Write it down.** The
rest of this guide calls it `<SERVER_IP>`. Easiest: save it in a variable that
the later commands can use (in the same PowerShell window):

```powershell
$IP = (Get-Content infrastructure\ansible\inventory\lab.ini | Select-String 'ansible_host=(\S+)').Matches.Groups[1].Value
$IP
```

**b. Allow the IP in MongoDB Atlas:** Network Access → Add IP Address →
`<SERVER_IP>/32`. Remove old lab IPs while you are there.

**c. Run the playbook.** One command installs everything.

```powershell
.\infrastructure\ansible\ansible.ps1 ansible-playbook playbooks/site.yml
```

It runs these roles in order (`infrastructure/ansible/playbooks/site.yml`):

| Role | Sets up |
|---|---|
| `common` | Updates, base packages, SSH hardening, fail2ban |
| `docker` | Docker Engine |
| `k8s_tools` | kubectl, kind, Helm (pinned versions) |
| `kind_cluster` | The one-node Kubernetes cluster `mogo` |
| `traefik` | Ingress controller: serves the public website on ports 80/443 |
| `argocd` | Argo CD (GitOps deployer), on NodePort 30080 |
| `monitoring` | Prometheus, Grafana (NodePort 30300), Alertmanager, plus a random Grafana admin password |

The first run takes about 10–15 minutes. The end should read `failed=0`. It is
safe to run again: finished steps are skipped (`ok`), and only missing ones run
(`changed`).

---

## 4. Add Mogo's secret settings

The backend reads its API keys from a Kubernetes **Secret** named
`mogo-backend-env`. It is built from your `.env` and never goes into Git.

> **Before you copy `.env`:** the lab has no HTTPS. Make sure `APP_ENV` is
> **not** `production`. In production mode the backend marks login cookies as
> HTTPS-only, and logins over plain HTTP silently fail. Set
> `FRONTEND_URL=http://<SERVER_IP>`: the "forgot password" emails link to it.
> The `SMTP_*` lines (Gmail app password) come along with the rest of `.env`.

```powershell
# 1. Copy .env to the server (kubectl runs there, not on your laptop)
scp -i $HOME\.ssh\Practice.pem .env ubuntu@${IP}:/tmp/mogo.env

# 2. Create the namespace and the Secret, then wipe the copy
ssh -i $HOME\.ssh\Practice.pem ubuntu@$IP "kubectl create namespace mogo --dry-run=client -o yaml | kubectl apply -f - && kubectl -n mogo create secret generic mogo-backend-env --from-env-file=/tmp/mogo.env && shred -u /tmp/mogo.env"
```

- `--from-env-file` turns every `KEY=value` line into one entry of the Secret.
  Lines starting with `#` are skipped. Don't put quotes around values: they
  would become part of the value.
- `shred -u` overwrites the copy and then deletes it, so it doesn't stay in `/tmp`.

**To change a value later:** edit `.env`, run the same two commands with
`kubectl -n mogo delete secret mogo-backend-env` added before `create`, then
restart the backend:
`ssh -i $HOME\.ssh\Practice.pem ubuntu@$IP "kubectl -n mogo rollout restart deployment backend"`.

---

## 5. Let Argo CD read the private repo (deploy key)

The GitHub repo is private. A **deploy key** is an SSH key that can open only
this one repo, and only for reading.

```powershell
# 1. Make a key pair (no passphrase: Argo CD must use it unattended)
ssh-keygen -t ed25519 -C "argocd-mogo-lab" -f $HOME\.ssh\argocd_mogo -N '""'

# 2. Give GitHub the PUBLIC half, read-only (never add --allow-write)
gh repo deploy-key add $HOME\.ssh\argocd_mogo.pub --repo AryanAbhale26/mogo_aiAgent --title "argocd-lab"

# 3. Copy the PRIVATE half to the server
scp -i $HOME\.ssh\Practice.pem $HOME\.ssh\argocd_mogo ubuntu@${IP}:/tmp/argocd_mogo

# 4. Store it as an Argo CD repository Secret, label it, wipe the copy
ssh -i $HOME\.ssh\Practice.pem ubuntu@$IP "kubectl -n argocd create secret generic repo-mogo --from-literal=type=git --from-literal=url=git@github.com:AryanAbhale26/mogo_aiAgent.git --from-file=sshPrivateKey=/tmp/argocd_mogo && kubectl -n argocd label secret repo-mogo argocd.argoproj.io/secret-type=repository && shred -u /tmp/argocd_mogo"

# 5. Delete both halves from your laptop: the private key now lives only in the cluster
Remove-Item $HOME\.ssh\argocd_mogo, $HOME\.ssh\argocd_mogo.pub
```

| Part | Why |
|---|---|
| `url=git@github.com:...` | Must be the **SSH** address. A deploy key does not work with `https://`. |
| `label ... secret-type=repository` | Argo CD only looks at Secrets with this label. Without it, the Secret is ignored. |

**Check:** Argo CD → Settings → Repositories shows the repo as **Successful**.

---

## 6. Deploy Mogo with Argo CD

The Application file `deployment/argocd/mogo-app.yml` tells Argo CD: "watch
`deployment/k8s/overlays/lab` on `main` and keep namespace `mogo` matching it".
You apply it **once**. After that, Argo CD deploys every change merged to `main`
by itself (it checks Git about every 3 minutes).

```powershell
Get-Content deployment\argocd\mogo-app.yml | ssh -i $HOME\.ssh\Practice.pem ubuntu@$IP "kubectl apply -f -"
```

Expected output: `application.argoproj.io/mogo created`.

**Check:**

```powershell
ssh -i $HOME\.ssh\Practice.pem ubuntu@$IP "kubectl -n argocd get applications; kubectl -n mogo get pods"
```

Wait for `SYNC STATUS: Synced`, `HEALTH STATUS: Healthy`, and the pods
`Running`. Then open the public site: **http://&lt;SERVER_IP&gt;/**

---

## 7. Open Argo CD and Grafana (SSH tunnel)

Argo CD and Grafana listen on **NodePorts** (fixed ports on the kind node). The
kind node is a Docker container on the server with its own internal IP,
`172.18.0.2`. That IP is not reachable from the internet, so you go through SSH.

Open a **separate** PowerShell window and leave it open while you work:

```powershell
ssh -i $HOME\.ssh\Practice.pem -N -L 8080:172.18.0.2:30080 -L 3000:172.18.0.2:30300 ubuntu@<SERVER_IP>
```

| Part | Meaning |
|---|---|
| `-L 8080:172.18.0.2:30080` | Laptop port 8080 → through SSH → kind node port 30080 (Argo CD) |
| `-L 3000:172.18.0.2:30300` | Laptop port 3000 → through SSH → kind node port 30300 (Grafana) |
| `-N` | Don't open a shell, just hold the tunnel. The window looks frozen: that's normal. |

Then in your browser:

| Tool | URL | Username |
|---|---|---|
| Argo CD | http://localhost:8080 | `admin` |
| Grafana | http://localhost:3000 | `admin` |

Press `Ctrl+C` in the tunnel window to close it.

**Optional, Prometheus UI** (it has no NodePort). This forwards it inside the
cluster and through SSH in one go:

```powershell
ssh -i $HOME\.ssh\Practice.pem -L 9090:localhost:9090 ubuntu@<SERVER_IP> "kubectl -n monitoring port-forward svc/monitoring-kube-prometheus-prometheus 9090:9090"
```

Then open http://localhost:9090.

---

## 8. Get the passwords

Both passwords are random, made on the server, and stored only in Kubernetes
Secrets. Kubernetes keeps Secret values in **base64**, a way of writing data as
plain letters. It is not encryption, so `base64 -d` decodes it.

**Argo CD `admin`:**

```powershell
ssh -i $HOME\.ssh\Practice.pem ubuntu@$IP "kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath='{.data.password}' | base64 -d; echo"
```

After your first login, change it (User Info → Update Password), then delete
the initial Secret so the first password doesn't linger:

```powershell
ssh -i $HOME\.ssh\Practice.pem ubuntu@$IP "kubectl -n argocd delete secret argocd-initial-admin-secret"
```

**Grafana `admin`:**

```powershell
ssh -i $HOME\.ssh\Practice.pem ubuntu@$IP "kubectl -n monitoring get secret grafana-admin -o jsonpath='{.data.admin-password}' | base64 -d; echo"
```

Don't paste these passwords into chats, tickets or screenshots.

**Useful Grafana dashboards** (Dashboards menu):

- *Node Exporter / Nodes*: the server's CPU, memory, disk and network.
- *Kubernetes / Compute Resources / Namespace (Pods)*: choose `mogo`, `argocd` or `monitoring`.
- *Kubernetes / Compute Resources / Cluster*: the whole cluster at a glance.

---

## 9. Pause the lab (save money)

Stopping keeps the disk, so the cluster and everything on it is still there next
time. You pay only for the 30 GB disk while it's stopped.

```powershell
.\infrastructure\ansible\stop-lab.ps1
```

**To resume:**

```powershell
.\infrastructure\ansible\start-lab.ps1
```

The server gets a **new public IP** on every start. So after resuming:

1. Read the new IP again (step 3a) and allow it in MongoDB Atlas (step 3b).
2. Use the new IP in your SSH and tunnel commands.
3. If SSH says the host is unknown, type `yes`. It's the same server under a new address.

---

## 10. Delete everything

This permanently deletes the server, its disk (cluster, Argo CD, Grafana data,
Secrets) and the network. Your code on GitHub and the S3 state bucket are kept,
so steps 2–6 can rebuild it.

```powershell
# 1. Preview what will be deleted (changes nothing)
terraform -chdir=infrastructure/terraform/environments/lab plan -destroy

# 2. Delete
terraform -chdir=infrastructure/terraform/environments/lab destroy
```

Type `yes` when asked. It should end with `Destroy complete! Resources: 12 destroyed.`

> Always use `-chdir=...` (or `cd` into `infrastructure\terraform\environments\lab`).
> Running `terraform destroy` in the repository root finds no resources and
> deletes **nothing**.

**Confirm it's gone:**

```powershell
aws ec2 describe-instances --filters Name=tag:Name,Values=mogo-lab-server --query "Reservations[].Instances[].State.Name" --output text
```

Expected: `terminated`, or nothing at all.

**Clean up outside AWS:**

```powershell
# Remove the now-useless deploy key from GitHub
gh repo deploy-key list --repo AryanAbhale26/mogo_aiAgent
gh repo deploy-key delete <KEY_ID> --repo AryanAbhale26/mogo_aiAgent
```

Also remove the lab IP from MongoDB Atlas → Network Access.

---

## 11. Quick reference

| Task | Command |
|---|---|
| Create server | `terraform -chdir=infrastructure/terraform/environments/lab apply` |
| Start server + update IP | `.\infrastructure\ansible\start-lab.ps1` |
| Install / repair everything | `.\infrastructure\ansible\ansible.ps1 ansible-playbook playbooks/site.yml` |
| Log in to server | `ssh -i $HOME\.ssh\Practice.pem ubuntu@<SERVER_IP>` |
| Tunnel (Argo CD + Grafana) | `ssh -i $HOME\.ssh\Practice.pem -N -L 8080:172.18.0.2:30080 -L 3000:172.18.0.2:30300 ubuntu@<SERVER_IP>` |
| Argo CD password | `ssh -i $HOME\.ssh\Practice.pem ubuntu@<SERVER_IP> "kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath='{.data.password}' \| base64 -d; echo"` |
| Grafana password | `ssh -i $HOME\.ssh\Practice.pem ubuntu@<SERVER_IP> "kubectl -n monitoring get secret grafana-admin -o jsonpath='{.data.admin-password}' \| base64 -d; echo"` |
| All pods | `ssh -i $HOME\.ssh\Practice.pem ubuntu@<SERVER_IP> "kubectl get pods -A"` |
| Stop server | `.\infrastructure\ansible\stop-lab.ps1` |
| Delete everything | `terraform -chdir=infrastructure/terraform/environments/lab destroy` |

(In the table, `\|` is just a `|` escaped for Markdown. Type a plain `|`.)

---

## 12. Troubleshooting

| What you see | Cause / fix |
|---|---|
| `ssh: Connection timed out` | Your home IP changed. Update `allowed_ssh_cidr` in `terraform.tfvars` and run `terraform ... apply`. |
| `Permission denied (publickey)` | Wrong key path. Check `$HOME\.ssh\Practice.pem` exists. |
| `cannot attach stdin to a TTY` | Old `ansible.ps1`. Pull `main`: the wrapper now works with or without a terminal. |
| Ansible `UNREACHABLE` | The server is stopped or its IP changed. Run `start-lab.ps1`. |
| Tunnel: `bind: address already in use` | Something on your laptop uses 8080 or 3000. Change the first number, e.g. `-L 8081:172.18.0.2:30080`. |
| Tunnel connects but page won't load | The kind node IP may differ. Check it: `ssh ... "docker inspect -f '{{.NetworkSettings.Networks.kind.IPAddress}}' mogo-control-plane"` |
| Argo CD shows no apps | The Application was never applied. Run step 6. |
| Argo CD repo: `permission denied` | The URL isn't the SSH one, or the deploy key is missing on GitHub (step 5). |
| Backend `CrashLoopBackOff` | Usually MongoDB Atlas is blocking the server IP (step 3b), or a key is missing from `mogo-backend-env`. Check: `kubectl -n mogo logs deploy/backend`. |
| Login works locally but not on the lab | `APP_ENV=production` sets HTTPS-only cookies. Use a non-production value on the HTTP lab (step 4). |
| `terraform destroy` → "0 destroyed" | You ran it in the wrong folder. Use `-chdir=...` (step 10). |
