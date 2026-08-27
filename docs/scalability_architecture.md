# PRAVIX Healthcare System — Scalability & Production Architecture Blueprint

## Executive Overview

This document outlines the **production scalability architecture** for deploying PRAVIX across state-wide public health infrastructure (e.g., Primary Health Centres [PHCs], Government Hospitals, and rural mobile kiosks across Tamil Nadu).

While the current MVP prototype demonstrates complete functional correctness, clinical safety guardrails, and voice-first triage on a single-node deployment, the underlying codebase was intentionally designed using **cloud-native, modular service boundaries** that allow horizontal scaling to support millions of concurrent citizen interactions.

---

## 1. Production High-Availability Architecture

```mermaid
flowchart TD
    subgraph Client Layer
        Mobile[Shared Kiosk Tablets / Mobile Devices]
        Web[Web Kiosk Terminals]
    end

    subgraph Edge & Security Layer
        CDN[Cloudflare / AWS CloudFront CDN]
        WAF[Web Application Firewall - WAF]
        ALB[Application Load Balancer / NGINX Ingress]
    end

    subgraph API Microservice Cluster [Kubernetes - EKS / GKE]
        API1[FastAPI Pod 1]
        API2[FastAPI Pod 2]
        API3[FastAPI Pod N (Autoscaled HPA)]
    end

    subgraph Asynchronous Messaging & Queue Layer
        Kafka[Apache Kafka / RabbitMQ Event Bus]
    end

    subgraph Dedicated Voice Worker Pool
        Worker1[STT/TTS Worker Pod 1 - Bhashini Pipeline]
        Worker2[STT/TTS Worker Pod 2 - Bhashini Pipeline]
        WorkerN[STT/TTS Worker Pod N]
    end

    subgraph Data & Storage Layer
        Redis[(Redis Cluster - Session & Rule Cache)]
        DBMaster[(PostgreSQL Primary - Writes)]
        DBReplica1[(PostgreSQL Read Replica 1)]
        DBReplica2[(PostgreSQL Read Replica 2)]
        S3[(AWS S3 / Object Storage - Audio & PDF Reports)]
    end

    Mobile --> CDN
    Web --> CDN
    CDN --> WAF
    WAF --> ALB
    ALB --> API1
    ALB --> API2
    ALB --> API3

    API1 --> Redis
    API2 --> Redis
    API3 --> Redis

    API1 --> Kafka
    API2 --> Kafka
    API3 --> Kafka

    Kafka --> Worker1
    Kafka --> Worker2
    Kafka --> WorkerN

    Worker1 --> S3
    Worker2 --> S3

    API1 --> DBMaster
    API1 --> DBReplica1
    API2 --> DBReplica2
```

---

## 2. Component Architecture Breakdown

### 2.1 Edge & Load Balancing
- **CDN & WAF**: Cloudflare / AWS CloudFront handles SSL/TLS termination, DDoS protection, static asset caching (React frontend, CSS, JS), and geo-location routing.
- **Ingress / Application Load Balancer**: NGINX Ingress Controller on Kubernetes distributes HTTP/HTTPS and WebSocket traffic across API pods using round-robin and least-connections algorithms.

### 2.2 Containerized API Layer (Kubernetes Microservices)
- **Horizontal Pod Autoscaling (HPA)**: FastAPI backend services run inside lightweight Docker containers orchestrated by Kubernetes. HPA automatically scales pod count based on CPU (>70%), memory, and request-per-second (RPS) metrics.
- **Stateless Design**: API pods hold zero session state. JWT tokens and database sessions are validated statelessly per request.

### 2.3 Asynchronous Message Queue (Voice Intake Pipeline)
- **Decoupled Architecture**: High-load voice processing (Speech-to-Text & Text-to-Speech) is decoupled from main HTTP request threads using **Apache Kafka** or **RabbitMQ**.
- **Buffering Spikes**: When thousands of patients simultaneously submit voice intake recordings during peak morning clinic hours, requests are queued in Kafka, preventing API thread starvation or 504 gateway timeouts.

### 2.4 Dedicated STT/TTS Worker Fleet (Bhashini AI Service)
- **Independent Scaling**: Voice processing is CPU/GPU-intensive. Worker pools (Celery / Ray on Kubernetes) scale independently from lighter API server pods.
- **Bhashini Speech AI Stack Integration**:
  - **Speech-to-Text (STT)**: Invokes Government of India Bhashini ULCA REST/gRPC pipeline for Tamil (`ta-IN`), Hindi (`hi-IN`), and regional Indian languages.
  - **Text-to-Speech (TTS)**: Converts generated follow-up questions into high-fidelity regional audio streams stored in S3 bucket storage.

### 2.5 Database Architecture (PostgreSQL & Redis)
- **Primary / Secondary Database Split**: Replaces single-file SQLite with Amazon RDS PostgreSQL or Distributed Cloud PostgreSQL.
  - **Primary Write Node**: Handles patient registrations, vitals inserts, prescription authorizations, and audit logging.
  - **Read Replicas**: Multiple read-only replicas handle doctor queue listing (`GET /doctors/queue`), patient search, and medical report JSON aggregation.
- **District-Level Sharding**: In nationwide deployment, patient databases can be partitioned regionally (e.g. District-wise sharding by Primary Health Centre zone).
- **Redis Cache Layer**: Caches static deterministic triage rules (`TRIAGE_RULES`), session auth tokens, and active doctor queue states to achieve sub-5ms response times for repeat queries.

---

## 3. Observability & Auto-Scaling Triggers

| Metric | Threshold | Auto-Scaling Action |
| :--- | :--- | :--- |
| **API Pod CPU Usage** | > 75% for 2 mins | Add +2 FastAPI Pods |
| **STT Queue Backlog** | > 100 queued voice jobs | Add +5 STT Worker Containers |
| **DB Read Connection Pool** | > 80% capacity | Spin up dynamic Read Replica |
| **P99 API Latency** | > 500ms | Trigger Traffic Throttling / ALB Rate Limit |

---

## 4. Architectural Readiness: Prototype vs. Production

> [!IMPORTANT]
> **Production Context Disclaimer for Reviewers & Faculty:**
> The current PRAVIX implementation is a fully functioning prototype designed for demonstration, validation, and academic review. It demonstrates **correct modular software architecture**:
> - Abstracted database layer (`SQLAlchemy` ORM prepared for PostgreSQL migration).
> - Modular service layers (`ai_service`, `audit_service`, `triage_engine`, `medication_service`).
> - Stateless JWT authentication and RESTful API design.
> 
> The production infrastructure components described in this blueprint (Kubernetes, Kafka, Bhashini API endpoints, AWS S3, Redis Cluster) represent the standard cloud deployment path required to scale PRAVIX from a single kiosk prototype to a state-wide public health network.

---

## 5. Presentation Guidance for Student Defense / Faculty Review

When presenting PRAVIX to faculty members or technical reviewers, use the following phrasing:

- **What to say**:
  > *"PRAVIX is built on a modular, cloud-native software architecture. The prototype runs locally on a clean FastAPI and SQLAlchemy backend, but it is explicitly architected for horizontal scalability using Kubernetes pod autoscaling, asynchronous message queues (Kafka) for voice processing, and PostgreSQL read replication for state-wide deployment."*

- **What to avoid**:
  > Avoid claiming that the prototype instance currently processes millions of live users on the laptop. Emphasize that the **system design and code boundaries are production-ready for horizontal scaling**.
