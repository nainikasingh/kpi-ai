# logic/mongo_queries.py
from motor.motor_asyncio import AsyncIOMotorClient
from bson import ObjectId
from config import MONGO_URI, DB_NAME
from typing import List, Dict, Any
import datetime
from utils.helpers import filter_data_by_role

client = None
db = None

async def connect_to_mongo():
    global client, db
    client = AsyncIOMotorClient(MONGO_URI)
    db = client[DB_NAME]

# Utility: safe object id conversion
def _oid(x):
    try:
        return ObjectId(x)
    except Exception:
        return x

async def get_latest_kpi_summary(limit: int = 20) -> List[Dict[str, Any]]:
    """
    Return latest kpientries with joined kpi and department info.
    """
    pipeline = [
        {"$sort": {"createdAt": -1}},
        {"$limit": limit},
        {"$lookup": {"from": "kpis", "localField": "kpiDefinitionId", "foreignField": "_id", "as": "kpi"}},
        {"$lookup": {"from": "departments", "localField": "departmentId", "foreignField": "_id", "as": "department"}},
        {"$project": {
            "date": 1, "fields": 1,
            "kpi": {"$arrayElemAt": ["$kpi", 0]},
            "department": {"$arrayElemAt": ["$department", 0]},
            "createdAt": 1
        }}
    ]
    return await db.kpientries.aggregate(pipeline).to_list(length=limit)

async def get_underperforming_departments(limit:int = 50) -> List[Dict[str,Any]]:
    pipeline = [
        {"$sort": {"createdAt": -1}},
        {"$limit": limit},
        {"$lookup": {"from": "kpis", "localField": "kpiDefinitionId", "foreignField": "_id", "as": "kpi"}},
        {"$lookup": {"from": "departments", "localField": "departmentId", "foreignField": "_id", "as": "department"}},
        {"$project": {
            "value": {"$ifNull": ["$fields.value", "$fields.percentage", "$fields.value_numeric"]},
            "target": {"$arrayElemAt": ["$kpi.targetValue", 0]},
            "department": {"$arrayElemAt": ["$department.displayName", 0]},
            "kpi_name": {"$arrayElemAt": ["$kpi.displayName", 0]},
        }},
        {"$match": {"$expr": {"$and": [
            {"$ne": ["$value", None]},
            {"$ne": ["$target", None]},
            {"$lt": ["$value", "$target"]}
        ]}}},
        {"$group": {
            "_id": "$department",
            "under_kpis": {"$push": {"kpi": "$kpi_name", "value": "$value", "target": "$target"}},
            "count": {"$sum": 1}
        }},
        {"$sort": {"count": -1}}
    ]
    return await db.kpientries.aggregate(pipeline).to_list(length=20)

async def get_top_performing_departments(limit:int = 50) -> List[Dict[str,Any]]:
    pipeline = [
        {"$sort": {"createdAt": -1}},
        {"$limit": limit},
        {"$lookup": {"from": "kpis", "localField": "kpiDefinitionId", "foreignField": "_id", "as": "kpi"}},
        {"$lookup": {"from": "departments", "localField": "departmentId", "foreignField": "_id", "as": "department"}},
        {"$project": {
            "value": {"$ifNull": ["$fields.value", "$fields.percentage", "$fields.value_numeric"]},
            "target": {"$arrayElemAt": ["$kpi.targetValue", 0]},
            "department": {"$arrayElemAt": ["$department.displayName", 0]},
            "kpi_name": {"$arrayElemAt": ["$kpi.displayName", 0]},
        }},
        {"$match": {"$expr": {"$and": [
            {"$ne": ["$value", None]},
            {"$ne": ["$target", None]},
            {"$gte": ["$value", "$target"]}
        ]}}},
        {"$group": {
            "_id": "$department",
            "over_kpis": {"$push": {"kpi": "$kpi_name", "value": "$value", "target": "$target"}},
            "count": {"$sum": 1}
        }},
        {"$sort": {"count": -1}}
    ]
    return await db.kpientries.aggregate(pipeline).to_list(length=20)

async def get_unachieved_kpis(limit:int = 200) -> List[Dict[str,Any]]:
    pipeline = [
        {"$sort": {"createdAt": -1}},
        {"$limit": limit},
        {"$lookup": {"from": "kpis", "localField": "kpiDefinitionId", "foreignField": "_id", "as": "kpi"}},
        {"$lookup": {"from": "departments", "localField": "departmentId", "foreignField": "_id", "as": "department"}},
        {"$project": {
            "date":1,
            "fields":1,
            "kpi": {"$arrayElemAt": ["$kpi", 0]},
            "department": {"$arrayElemAt": ["$department.displayName", 0]}
        }},
        {"$project": {
            "date":1,
            "department":1,
            "kpi_name": "$kpi.displayName",
            "target": "$kpi.targetValue",
            "value": {"$ifNull": ["$fields.value", "$fields.percentage", "$fields.value_numeric"]}
        }},
        {"$match": {"$expr": {"$and": [
            {"$ne": ["$value", None]},
            {"$ne": ["$target", None]},
            {"$lt": ["$value", "$target"]}
        ]}}},
        {"$project": {
            "_id": 0,
            "kpi_name": 1,
            "department": 1,
            "target": 1,
            "value": 1,
            "gap": {"$subtract": ["$target", "$value"]},
            "date":1
        }}
    ]
    return await db.kpientries.aggregate(pipeline).to_list(length=limit)

async def get_kpi_by_name(name:str):
    return await db.kpis.find_one({"$or":[{"displayName":{"$regex":name,"$options":"i"}},{"name":{"$regex":name,"$options":"i"}}]})

async def get_kpi_entries_in_range(kpi_def_id, start_date, end_date, department_id=None):
    q = {"kpiDefinitionId": _oid(kpi_def_id)}
    # date in DB might be string or date; try createdAt
    q["createdAt"] = {"$gte": start_date, "$lte": end_date}
    if department_id:
        q["departmentId"] = _oid(department_id)
    return await db.kpientries.find(q).sort("createdAt", 1).to_list(length=1000)

async def get_departments_list():
    return await db.departments.find({}).to_list(length=200)

async def get_users_list():
    return await db.users.find({}).to_list(length=1000)

# custom trend for a department last quarter
async def get_kpi_trends_for_department(department_id, start_date, end_date):
    pipeline = [
        {"$match": {"departmentId": _oid(department_id), "createdAt": {"$gte": start_date, "$lte": end_date}}},
        {"$lookup": {"from":"kpis", "localField":"kpiDefinitionId", "foreignField":"_id", "as":"kpi"}},
        {"$project": {
            "kpi": {"$arrayElemAt":["$kpi.displayName",0]},
            "value": {"$ifNull":["$fields.value","$fields.percentage","$fields.value_numeric"]},
            "date":"$createdAt"
        }},
        {"$sort":{"date":1}}
    ]
    return await db.kpientries.aggregate(pipeline).to_list(length=1000)


def get_performance_data(user, start_date, end_date):
    entries = filter_data_by_role(user, "kpientries", {
        "date": {"$gte": start_date, "$lte": end_date}
    })
    return list(entries)

def get_target_data(user):
    kpis = filter_data_by_role(user, "kpis")
    return list(kpis)

def get_time_based_kpis(user, start_date, end_date):
    entries = filter_data_by_role(user, "kpientries", {
        "date": {"$gte": start_date, "$lte": end_date}
    })
    return list(entries)