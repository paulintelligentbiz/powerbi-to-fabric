# Power BI to Fabric

Materials for a conference session on moving from Power BI to Microsoft Fabric.

## Overview

This repository holds the slides, demos, and sample assets for the session. It covers how existing Power BI workloads (semantic models, reports, dataflows) map onto Microsoft Fabric, and how to plan and carry out the move.

## Branches

| Branch | Contents |
| ------ | -------- |
| `Start` | Only the starting point: `PowerBI-Files/Airline Performance-local files.pbix`, a Power BI report on local CSV files |
| `Finish` | The finished solution (same as `main`) |

## Contents

| Path | Purpose |
| ---- | ------- |
| `PowerBI-Files/Airline Performance-local files.pbix` and `PowerBI-Files/PowerBI-Project/` | The local-files Power BI file and its project (PBIP) |
| `PowerBI-Files/Airline Performance-enterprise/` | The Fabric version: Direct Lake model *Airline Performance-enterprise* and report *Airline Performance Trip Planner* |
| `Fabric/` | Scripts that build the Fabric solution step by step: lakehouses, shortcuts, copy job, dataflows, notebooks, model and report |
| `Presentation-Instructions.md` | The demo steps (00 Restart – 07 Create report) and the command-line run book |
| `Presentation-RunSheet.xlsx` | Each step with its measured run time, for a second monitor during the talk |

Fabric workspaces: **PBI 2 Fabric START** (where the demo runs live) and **PBI 2 Fabric FINISH** (the completed solution).

## Getting started

1. Clone the repository:
   ```powershell
   git clone --branch Finish https://github.com/paulintelligentbiz/powerbi-to-fabric.git
   ```
2. Follow [Presentation-Instructions.md](Presentation-Instructions.md).

## Prerequisites

- Power BI Desktop (latest version)
- Access to a Microsoft Fabric capacity or trial
- [Fabric CLI](https://aka.ms/fabric-cli) (`fab`), Python 3 and Git Bash for the `Fabric/` scripts
