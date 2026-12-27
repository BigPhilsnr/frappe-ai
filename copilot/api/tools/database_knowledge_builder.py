"""
Database Knowledge Builder for Frappe Copilot

This tool explores the entire database schema, DocTypes, and relationships,
then stores them as vector embeddings in ChromaDB for intelligent system building.

Features:
- Discovers all tables and columns
- Maps relationships between tables
- Extracts DocType metadata (fields, links, child tables)
- Stores knowledge as semantic embeddings
- Enables intelligent schema understanding for the planning agent
"""

import frappe
from frappe import _
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
import json

logger = logging.getLogger(__name__)


class DatabaseKnowledgeBuilder:
    """Build and maintain a comprehensive database knowledge base in ChromaDB"""
    
    def __init__(self, namespace: str = "database_schema"):
        """
        Initialize the knowledge builder
        
        Args:
            namespace: Namespace for storing knowledge (default: "database_schema")
        """
        self.namespace = namespace
        
        # Import ChromaDB memory tool
        try:
            from copilot.api.tools.chroma_memory import chroma_memory
            self.chroma_memory = chroma_memory
            logger.info("DatabaseKnowledgeBuilder initialized with ChromaDB")
        except Exception as e:
            logger.error(f"Failed to initialize ChromaDB: {e}")
            raise
    
    def explore_table_schema(self, table_name: str) -> Dict[str, Any]:
        """
        Explore a single table's schema
        
        Args:
            table_name: Name of the table to explore
            
        Returns:
            Dict with table metadata
        """
        try:
            # Get column information
            columns = frappe.db.sql("""
                SELECT 
                    COLUMN_NAME,
                    DATA_TYPE,
                    CHARACTER_MAXIMUM_LENGTH,
                    IS_NULLABLE,
                    COLUMN_KEY,
                    EXTRA,
                    COLUMN_DEFAULT,
                    COLUMN_COMMENT
                FROM INFORMATION_SCHEMA.COLUMNS
                WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s
                ORDER BY ORDINAL_POSITION
            """, (frappe.conf.db_name, table_name), as_dict=True)
            
            # Get foreign keys
            foreign_keys = frappe.db.sql("""
                SELECT 
                    COLUMN_NAME,
                    REFERENCED_TABLE_NAME,
                    REFERENCED_COLUMN_NAME
                FROM INFORMATION_SCHEMA.KEY_COLUMN_USAGE
                WHERE TABLE_SCHEMA = %s 
                AND TABLE_NAME = %s
                AND REFERENCED_TABLE_NAME IS NOT NULL
            """, (frappe.conf.db_name, table_name), as_dict=True)
            
            # Get indexes
            indexes = frappe.db.sql("""
                SELECT 
                    INDEX_NAME,
                    COLUMN_NAME,
                    NON_UNIQUE
                FROM INFORMATION_SCHEMA.STATISTICS
                WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s
                AND INDEX_NAME != 'PRIMARY'
            """, (frappe.conf.db_name, table_name), as_dict=True)
            
            return {
                "table_name": table_name,
                "columns": columns,
                "foreign_keys": foreign_keys,
                "indexes": indexes,
                "column_count": len(columns),
                "has_foreign_keys": len(foreign_keys) > 0
            }
            
        except Exception as e:
            logger.error(f"Error exploring table {table_name}: {e}")
            return None
    
    def explore_doctype_metadata(self, doctype: str) -> Dict[str, Any]:
        """
        Explore DocType metadata including fields and relationships
        
        Args:
            doctype: Name of the DocType
            
        Returns:
            Dict with DocType metadata
        """
        try:
            # Get DocType meta
            meta = frappe.get_meta(doctype)
            
            # Extract field information
            fields = []
            link_fields = []
            child_tables = []
            
            for field in meta.fields:
                field_info = {
                    "fieldname": field.fieldname,
                    "label": field.label,
                    "fieldtype": field.fieldtype,
                    "options": field.options,
                    "reqd": field.reqd,
                    "unique": field.unique,
                    "in_list_view": field.in_list_view,
                    "in_standard_filter": field.in_standard_filter,
                    "description": field.description
                }
                fields.append(field_info)
                
                # Track Link fields (references to other DocTypes)
                if field.fieldtype == "Link":
                    link_fields.append({
                        "fieldname": field.fieldname,
                        "label": field.label,
                        "linked_doctype": field.options
                    })
                
                # Track Table fields (child tables)
                if field.fieldtype == "Table":
                    child_tables.append({
                        "fieldname": field.fieldname,
                        "label": field.label,
                        "child_doctype": field.options
                    })
            
            # Get naming rule
            naming_rule = meta.autoname or "name"
            
            # Get permissions
            permissions = []
            for perm in meta.permissions:
                permissions.append({
                    "role": perm.role,
                    "read": perm.read,
                    "write": perm.write,
                    "create": perm.create,
                    "delete": perm.delete,
                    "submit": perm.submit
                })
            
            return {
                "doctype": doctype,
                "module": meta.module,
                "is_submittable": meta.is_submittable,
                "is_child": meta.istable,
                "is_single": meta.issingle,
                "is_tree": meta.is_tree,
                "naming_rule": naming_rule,
                "title_field": meta.title_field,
                "fields": fields,
                "link_fields": link_fields,
                "child_tables": child_tables,
                "field_count": len(fields),
                "link_count": len(link_fields),
                "permissions": permissions,
                "description": meta.description or ""
            }
            
        except Exception as e:
            logger.error(f"Error exploring DocType {doctype}: {e}")
            return None
    
    def build_table_knowledge_entry(self, table_schema: Dict[str, Any]) -> str:
        """
        Build a natural language knowledge entry for a table
        
        Args:
            table_schema: Table schema dict from explore_table_schema
            
        Returns:
            Natural language description for embedding
        """
        table_name = table_schema["table_name"]
        columns = table_schema["columns"]
        foreign_keys = table_schema["foreign_keys"]
        
        # Build column descriptions
        column_list = []
        primary_keys = []
        nullable_fields = []
        
        for col in columns:
            col_desc = f"{col['COLUMN_NAME']} ({col['DATA_TYPE']}"
            if col['CHARACTER_MAXIMUM_LENGTH']:
                col_desc += f"({col['CHARACTER_MAXIMUM_LENGTH']})"
            col_desc += ")"
            
            if col['COLUMN_KEY'] == 'PRI':
                primary_keys.append(col['COLUMN_NAME'])
            
            if col['IS_NULLABLE'] == 'YES':
                nullable_fields.append(col['COLUMN_NAME'])
            
            if col['COLUMN_COMMENT']:
                col_desc += f" - {col['COLUMN_COMMENT']}"
            
            column_list.append(col_desc)
        
        # Build foreign key descriptions
        fk_descriptions = []
        for fk in foreign_keys:
            fk_descriptions.append(
                f"{fk['COLUMN_NAME']} references {fk['REFERENCED_TABLE_NAME']}.{fk['REFERENCED_COLUMN_NAME']}"
            )
        
        # Construct natural language entry
        entry = f"Database Table: {table_name}\n\n"
        entry += f"This table has {len(columns)} columns.\n\n"
        
        if primary_keys:
            entry += f"Primary Key(s): {', '.join(primary_keys)}\n\n"
        
        entry += "Columns:\n"
        entry += "\n".join([f"- {col}" for col in column_list])
        entry += "\n\n"
        
        if fk_descriptions:
            entry += "Foreign Key Relationships:\n"
            entry += "\n".join([f"- {fk}" for fk in fk_descriptions])
            entry += "\n\n"
        
        if nullable_fields:
            entry += f"Nullable fields: {', '.join(nullable_fields[:10])}"
            if len(nullable_fields) > 10:
                entry += f" and {len(nullable_fields) - 10} more"
            entry += "\n"
        
        return entry
    
    def build_doctype_knowledge_entry(self, doctype_meta: Dict[str, Any]) -> str:
        """
        Build a natural language knowledge entry for a DocType
        
        Args:
            doctype_meta: DocType metadata from explore_doctype_metadata
            
        Returns:
            Natural language description for embedding
        """
        doctype = doctype_meta["doctype"]
        
        entry = f"DocType: {doctype}\n\n"
        
        # Basic info
        entry += f"Module: {doctype_meta['module']}\n"
        
        if doctype_meta.get('description'):
            entry += f"Description: {doctype_meta['description']}\n"
        
        entry += f"\nType: "
        if doctype_meta['is_single']:
            entry += "Single DocType (singleton)\n"
        elif doctype_meta['is_child']:
            entry += "Child Table DocType\n"
        elif doctype_meta['is_tree']:
            entry += "Tree DocType (hierarchical)\n"
        else:
            entry += "Standard DocType\n"
        
        if doctype_meta['is_submittable']:
            entry += "Submittable: Yes (has submitted state)\n"
        
        entry += f"\nNaming: {doctype_meta['naming_rule']}\n"
        
        if doctype_meta['title_field']:
            entry += f"Title Field: {doctype_meta['title_field']}\n"
        
        # Fields
        entry += f"\n{doctype} has {doctype_meta['field_count']} fields:\n\n"
        
        mandatory_fields = [f for f in doctype_meta['fields'] if f['reqd']]
        if mandatory_fields:
            entry += "Mandatory Fields:\n"
            for field in mandatory_fields[:15]:  # Limit to first 15
                entry += f"- {field['fieldname']} ({field['fieldtype']})"
                if field['label']:
                    entry += f" - {field['label']}"
                entry += "\n"
            if len(mandatory_fields) > 15:
                entry += f"  ... and {len(mandatory_fields) - 15} more mandatory fields\n"
            entry += "\n"
        
        # Link fields (relationships)
        if doctype_meta['link_fields']:
            entry += f"Links to Other DocTypes ({len(doctype_meta['link_fields'])}):\n"
            for link in doctype_meta['link_fields'][:20]:  # Limit to first 20
                entry += f"- {link['fieldname']} → {link['linked_doctype']}"
                if link['label']:
                    entry += f" ({link['label']})"
                entry += "\n"
            if len(doctype_meta['link_fields']) > 20:
                entry += f"  ... and {len(doctype_meta['link_fields']) - 20} more links\n"
            entry += "\n"
        
        # Child tables
        if doctype_meta['child_tables']:
            entry += "Child Tables:\n"
            for child in doctype_meta['child_tables']:
                entry += f"- {child['fieldname']} (Table: {child['child_doctype']})\n"
            entry += "\n"
        
        # Common field types summary
        field_types = {}
        for field in doctype_meta['fields']:
            ftype = field['fieldtype']
            field_types[ftype] = field_types.get(ftype, 0) + 1
        
        entry += "Field Types Distribution:\n"
        for ftype, count in sorted(field_types.items(), key=lambda x: x[1], reverse=True)[:10]:
            entry += f"- {ftype}: {count} fields\n"
        
        return entry
    
    def store_knowledge(self, content: str, metadata: Dict[str, Any]) -> bool:
        """
        Store a knowledge entry in ChromaDB
        
        Args:
            content: Natural language content to store
            metadata: Metadata dict
            
        Returns:
            bool indicating success
        """
        try:
            result = self.chroma_memory(
                action="record",
                namespace=self.namespace,
                content=content,
                metadata=metadata
            )
            
            return result.get("status") == "success"
            
        except Exception as e:
            logger.error(f"Error storing knowledge: {e}")
            return False
    
    def build_complete_knowledge_base(self) -> Dict[str, Any]:
        """
        Build the complete database knowledge base
        
        Returns:
            Dict with statistics
        """
        logger.info("Starting complete knowledge base build...")
        
        stats = {
            "tables_processed": 0,
            "tables_failed": 0,
            "doctypes_processed": 0,
            "doctypes_failed": 0,
            "total_stored": 0,
            "start_time": datetime.now().isoformat()
        }
        
        # Get all tables
        tables = frappe.db.sql("""
            SELECT TABLE_NAME
            FROM INFORMATION_SCHEMA.TABLES
            WHERE TABLE_SCHEMA = %s
            AND TABLE_TYPE = 'BASE TABLE'
            ORDER BY TABLE_NAME
        """, (frappe.conf.db_name,), as_dict=True)
        
        logger.info(f"Found {len(tables)} tables to process")
        
        # Process tables
        for table in tables:
            table_name = table['TABLE_NAME']
            
            try:
                # Explore table schema
                schema = self.explore_table_schema(table_name)
                
                if schema:
                    # Build knowledge entry
                    content = self.build_table_knowledge_entry(schema)
                    
                    # Store in ChromaDB
                    metadata = {
                        "type": "table",
                        "table_name": table_name,
                        "column_count": schema['column_count'],
                        "has_foreign_keys": schema['has_foreign_keys'],
                        "timestamp": datetime.now().isoformat()
                    }
                    
                    if self.store_knowledge(content, metadata):
                        stats["tables_processed"] += 1
                        stats["total_stored"] += 1
                    else:
                        stats["tables_failed"] += 1
                else:
                    stats["tables_failed"] += 1
                    
            except Exception as e:
                logger.error(f"Failed to process table {table_name}: {e}")
                stats["tables_failed"] += 1
        
        # Get all DocTypes
        doctypes = frappe.get_all("DocType", 
            filters={"istable": 0}, 
            fields=["name", "module", "custom"],
            order_by="name"
        )
        
        logger.info(f"Found {len(doctypes)} DocTypes to process")
        
        # Process DocTypes
        for dt in doctypes:
            doctype = dt['name']
            
            try:
                # Explore DocType metadata
                meta = self.explore_doctype_metadata(doctype)
                
                if meta:
                    # Build knowledge entry
                    content = self.build_doctype_knowledge_entry(meta)
                    
                    # Store in ChromaDB
                    metadata = {
                        "type": "doctype",
                        "doctype": doctype,
                        "module": meta['module'],
                        "is_submittable": meta['is_submittable'],
                        "is_child": meta['is_child'],
                        "is_tree": meta['is_tree'],
                        "field_count": meta['field_count'],
                        "link_count": meta['link_count'],
                        "custom": dt.get('custom', 0),
                        "timestamp": datetime.now().isoformat()
                    }
                    
                    if self.store_knowledge(content, metadata):
                        stats["doctypes_processed"] += 1
                        stats["total_stored"] += 1
                    else:
                        stats["doctypes_failed"] += 1
                else:
                    stats["doctypes_failed"] += 1
                    
            except Exception as e:
                logger.error(f"Failed to process DocType {doctype}: {e}")
                stats["doctypes_failed"] += 1
        
        stats["end_time"] = datetime.now().isoformat()
        
        logger.info(f"Knowledge base build complete: {stats}")
        
        return stats
    
    def query_knowledge(self, query: str, max_results: int = 10) -> Dict[str, Any]:
        """
        Query the knowledge base semantically
        
        Args:
            query: Natural language query
            max_results: Maximum results to return
            
        Returns:
            Dict with matching knowledge entries
        """
        try:
            result = self.chroma_memory(
                action="retrieve",
                namespace=self.namespace,
                query=query,
                max_results=max_results,
                min_similarity=0.3
            )
            
            if result.get("status") == "success":
                return result["content"][0]["json"]
            else:
                return {"memories": [], "total": 0}
                
        except Exception as e:
            logger.error(f"Error querying knowledge: {e}")
            return {"memories": [], "total": 0, "error": str(e)}
    
    def get_related_doctypes(self, doctype: str) -> List[str]:
        """
        Get DocTypes related to the given DocType through Link fields
        
        Args:
            doctype: DocType name
            
        Returns:
            List of related DocType names
        """
        try:
            # Query knowledge base for this DocType
            query_result = self.query_knowledge(f"DocType {doctype} links relationships", max_results=5)
            
            # Extract linked DocTypes from the result
            related = set()
            
            for memory in query_result.get("memories", []):
                metadata = memory.get("metadata", {})
                if metadata.get("doctype") == doctype:
                    # Parse the content to extract linked DocTypes
                    content = memory.get("content", "")
                    # Look for pattern: "fieldname → LinkedDocType"
                    import re
                    links = re.findall(r'→\s+([A-Za-z0-9\s]+)(?:\s+\(|$)', content)
                    related.update([link.strip() for link in links])
            
            return list(related)
            
        except Exception as e:
            logger.error(f"Error getting related DocTypes: {e}")
            return []
    
    def clear_knowledge_base(self) -> bool:
        """
        Clear all knowledge from the database schema namespace
        
        Returns:
            bool indicating success
        """
        try:
            # Get all memories
            result = self.chroma_memory(
                action="list",
                namespace=self.namespace,
                max_results=10000
            )
            
            if result.get("status") == "success":
                memories = result["content"][0]["json"]["memories"]
                
                # Delete each memory
                deleted_count = 0
                for memory in memories:
                    delete_result = self.chroma_memory(
                        action="delete",
                        namespace=self.namespace,
                        memory_id=memory["memory_id"]
                    )
                    if delete_result.get("status") == "success":
                        deleted_count += 1
                
                logger.info(f"Cleared {deleted_count} knowledge entries")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error clearing knowledge base: {e}")
            return False


# Utility functions for Frappe integration

@frappe.whitelist()
def build_knowledge_base():
    """
    API endpoint to build the complete database knowledge base
    
    Returns:
        Dict with statistics
    """
    try:
        builder = DatabaseKnowledgeBuilder()
        stats = builder.build_complete_knowledge_base()
        
        return {
            "success": True,
            "statistics": stats
        }
        
    except Exception as e:
        logger.error(f"Error building knowledge base: {e}", exc_info=True)
        return {
            "success": False,
            "error": str(e)
        }


@frappe.whitelist()
def query_schema_knowledge(query: str, max_results: int = 10):
    """
    API endpoint to query the schema knowledge base
    
    Args:
        query: Natural language query
        max_results: Maximum results to return
        
    Returns:
        Dict with matching knowledge entries
    """
    try:
        builder = DatabaseKnowledgeBuilder()
        results = builder.query_knowledge(query, max_results)
        
        return {
            "success": True,
            "results": results
        }
        
    except Exception as e:
        logger.error(f"Error querying knowledge: {e}", exc_info=True)
        return {
            "success": False,
            "error": str(e)
        }


@frappe.whitelist()
def get_knowledge_statistics():
    """
    Get statistics about the knowledge base
    
    Returns:
        Dict with statistics
    """
    try:
        builder = DatabaseKnowledgeBuilder()
        
        # Get all knowledge entries
        result = builder.chroma_memory(
            action="list",
            namespace="database_schema",
            max_results=10000
        )
        
        if result.get("status") == "success":
            memories = result["content"][0]["json"]["memories"]
            
            # Count by type
            tables = sum(1 for m in memories if m.get("metadata", {}).get("type") == "table")
            doctypes = sum(1 for m in memories if m.get("metadata", {}).get("type") == "doctype")
            
            return {
                "success": True,
                "total_entries": len(memories),
                "tables": tables,
                "doctypes": doctypes
            }
        
        return {
            "success": False,
            "error": "Could not retrieve knowledge base"
        }
        
    except Exception as e:
        logger.error(f"Error getting statistics: {e}", exc_info=True)
        return {
            "success": False,
            "error": str(e)
        }


@frappe.whitelist()
def clear_knowledge_base():
    """
    API endpoint to clear the knowledge base
    
    Returns:
        Dict with success status
    """
    try:
        builder = DatabaseKnowledgeBuilder()
        success = builder.clear_knowledge_base()
        
        return {
            "success": success,
            "message": "Knowledge base cleared" if success else "Failed to clear knowledge base"
        }
        
    except Exception as e:
        logger.error(f"Error clearing knowledge base: {e}", exc_info=True)
        return {
            "success": False,
            "error": str(e)
        }
