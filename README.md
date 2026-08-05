# CohortProject
Every day updation

# DSA_COACH_Tree

## Project Overview

DSA_COACH_Tree is an AI-powered learning assistant designed to help students master Tree Data Structures and Algorithms through personalized tutoring, Retrieval Augmented Generation (RAG), memory-based conversations, and intelligent agent workflows.

The system combines:

- Large Language Models (LLMs)
- Retrieval Augmented Generation (RAG)
- Conversational Memory
- Agentic AI Workflows
- Vector Search using FAISS

to create an adaptive and interactive learning experience.

---

# Problem Statement

Many students struggle with Tree Data Structures due to:

- Complex traversal techniques
- Recursive problem-solving
- AVL and Red-Black Tree balancing
- Time and space complexity analysis
- Lack of personalized guidance
- Difficulty tracking learning progress

Traditional learning resources are static and cannot adapt to individual student needs.

---

# Proposed Solution

DSA_COACH_Tree acts as a personalized AI tutor focused entirely on Tree Data Structures and Algorithms.

The system can:

- Explain Tree concepts
- Recommend practice problems
- Review user code
- Track learning progress
- Remember previous conversations
- Retrieve information from uploaded notes and PDFs

---

# Project Objectives

1. Build an AI Tutor specialized in Tree DSA.
2. Implement Retrieval Augmented Generation (RAG).
3. Implement user memory for personalization.
4. Create a clean and interactive user interface.
5. Track student learning progress.
6. Provide intelligent coding assistance.

---

# Core Features

## Theory Tutor

Explains:

- Binary Tree
- Binary Search Tree
- AVL Tree
- Heap
- Red Black Tree
- Segment Tree
- Trie

---

## Problem Recommendation Engine

Provides:

- Easy Questions
- Medium Questions
- Hard Questions

based on user proficiency.

---

## Code Review Assistant

Analyzes:

- Python Solutions
- Java Solutions

Provides:

- Bug Detection
- Optimization Suggestions
- Complexity Analysis

---

## Personalized Learning Memory

Stores:

- Completed Topics
- Weak Areas
- Learning History
- Previous Conversations

Allows personalized follow-up sessions.

---

## RAG Knowledge Retrieval

Retrieves information from:

- PDFs
- Notes
- Question Banks
- Interview Preparation Documents

before generating responses.

---

# System Workflow

User Query

↓

Memory Manager

↓

FAISS Retriever

↓

Relevant Context Retrieved

↓

AI Agent

↓

LLM (Ollama)

↓

Final Response

↓

Memory Updated

---

# Technology Stack

## Frontend

- Streamlit

## Backend

- Python

## LLM

- Ollama
- Qwen 2.5 Coder

## Framework

- LangChain

## Vector Database

- FAISS (Facebook AI Similarity Search)

## Embeddings

- Nomic Embed Text
- Sentence Transformers

## Memory

- LangChain Memory
- Session-Based Storage

---

# RAG Pipeline

1. Load PDFs and Notes
2. Split Documents into Chunks
3. Generate Embeddings
4. Store Embeddings in FAISS
5. Retrieve Relevant Chunks
6. Provide Context to LLM
7. Generate Accurate Response

---

# Folder Structure

```text
DSA_COACH_Tree/
│
├── app/
│   └── main.py
│
├── rag/
│   ├── ingest.py
│   ├── embeddings.py
│   ├── retriever.py
│   └── faiss_store/
│
├── memory/
│   └── memory_manager.py
│
├── agent/
│   ├── agent.py
│   └── prompts.py
│
├── knowledge_base/
│   ├── pdfs/
│   ├── notes/
│   └── questions/
│
├── docs/
│   ├── architecture.md
│   └── workflow.md
│
├── tests/
│
├── .env
├── .gitignore
├── requirements.txt
└── README.md
```

---

# Future Scope

- Voice-Based Learning
- LeetCode Integration
- Interview Simulation Mode
- Multi-Topic DSA Coach
- Personalized Study Plans
- Performance Analytics Dashboard

---

# Team Information

Project Name:
DSA_COACH_Tree

Team Lead:
Sumit Panda

Domain:
Generative AI + RAG + Memory + Agentic AI

Academic Project:
GenAI Training Program

