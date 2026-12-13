"""Dynamic concept graph generation and interactive node expansion service."""

from __future__ import annotations

import math
import uuid

from pydantic import BaseModel, Field
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.core.security import sanitize_user_text
from app.models.dynamic_learning import DynamicKnowledgeGraph
from app.models.user import User
from app.schemas.dynamic_learning import (
    DynamicKnowledgeEdgeSpec,
    DynamicKnowledgeNodeSpec,
)
from app.services.personalization_service import LearningContextService, PersonalizationService


class _GeneratedGraphPayload(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    topic: str = Field(min_length=2, max_length=180)
    summary: str = Field(min_length=5, max_length=1200)
    nodes: list[DynamicKnowledgeNodeSpec] = Field(min_length=3, max_length=24)
    edges: list[DynamicKnowledgeEdgeSpec] = Field(default_factory=list, max_length=48)


class _ExpandedSubgraphPayload(BaseModel):
    new_nodes: list[DynamicKnowledgeNodeSpec] = Field(min_length=1, max_length=6)
    new_edges: list[DynamicKnowledgeEdgeSpec] = Field(min_length=1, max_length=12)


def _auto_layout_nodes(nodes: list[DynamicKnowledgeNodeSpec]) -> list[DynamicKnowledgeNodeSpec]:
    """Ensure every node has readable 2D SVG coordinates inside [90..810, 70..450]."""
    if not nodes:
        return nodes
    root = nodes[0]
    root.x = 450.0
    root.y = 255.0
    ring_nodes = nodes[1:]
    count = len(ring_nodes)
    for idx, node in enumerate(ring_nodes):
        angle = (2.0 * math.pi * idx) / max(1, count)
        rx = 265.0 if node.depth <= 1 else 340.0
        ry = 165.0 if node.depth <= 1 else 210.0
        node.x = round(450.0 + rx * math.cos(angle), 1)
        node.y = round(255.0 + ry * math.sin(angle), 1)
    return nodes


class DynamicKnowledgeService:
    """Creates and expands dynamic user-driven concept maps for any subject."""

    @staticmethod
    async def generate_graph(
        db: Session,
        user: User,
        *,
        topic: str,
        session_id: uuid.UUID | None = None,
        learner_level: str | None = None,
        research_context: str = "",
        provider: str | None = None,
        model: str | None = None,
    ) -> tuple[DynamicKnowledgeGraph | None, bool, str | None]:
        profile = PersonalizationService.get_profile_dict(user, level_override=learner_level)
        guidance = PersonalizationService.format_prompt_guidance(profile)

        system_prompt = (
            "You are a Knowledge Architect for LEARNVERSE.\n"
            "Generate an interconnected interactive Concept Graph as strict JSON:\n"
            "{\n"
            '  "title": "Knowledge Map title",\n'
            '  "topic": "canonical topic",\n'
            '  "summary": "2-sentence overview of how the concepts fit together",\n'
            '  "nodes": [\n'
            "    {\n"
            '      "id": "node_root",\n'
            '      "label": "Short Concept Title",\n'
            '      "category": "core|prerequisite|mechanism|equation|application|pitfall",\n'
            '      "summary": "clear explanation tailored to learner level",\n'
            '      "equations": ["optional key formulas"],\n'
            '      "examples": ["concrete examples"],\n'
            '      "prerequisites": ["prerequisite concepts"],\n'
            '      "follow_ups": ["next topics to explore"],\n'
            '      "depth": 0\n'
            "    }\n"
            "  ],\n"
            '  "edges": [\n'
            '    {"id": "e1", "source": "node_id_1", "target": "node_id_2", '
            '"relationship": "requires|enables|governed_by|contrasts_with|applied_in"}\n'
            "  ]\n"
            "}\n"
            "Include 6 to 9 high-signal nodes covering prerequisites, core mechanisms, "
            "math/code laws, and real applications."
        )
        user_prompt = (
            f"{guidance}\n"
            f"{research_context}\n"
            f"Generate an interactive Concept Knowledge Map for: {topic}"
        )

        generated, resolved, err = await PersonalizationService.call_structured_llm(
            db,
            user,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            schema=_GeneratedGraphPayload,
            provider=provider,
            model=model,
            temperature=0.25,
        )
        if generated is None:
            return None, resolved.configured, err

        laid_out = _auto_layout_nodes(generated.nodes)
        graph = DynamicKnowledgeGraph(
            user_id=user.id,
            session_id=session_id,
            topic=sanitize_user_text(generated.topic)[:195],
            title=sanitize_user_text(generated.title)[:210],
            summary=sanitize_user_text(generated.summary),
            learner_level=profile["learner_level"],
            nodes_json=[n.model_dump() for n in laid_out],
            edges_json=[e.model_dump() for e in generated.edges],
        )
        db.add(graph)
        db.commit()
        db.refresh(graph)

        if session_id is not None:
            try:
                sess = LearningContextService.get_user_session(db, user, session_id)
                LearningContextService.link_module_artifact(db, sess, graph_id=graph.id)
            except NotFoundError:
                pass

        LearningContextService.upsert_library_item(
            db,
            user,
            item_type="knowledge_graph",
            title=graph.title,
            topic_label=graph.topic,
            summary=graph.summary[:400],
            reference_id=str(graph.id),
            session_id=session_id,
            reopen_route=f"/knowledge?graph={graph.id}"
            + (f"&session={session_id}" if session_id else ""),
            tags=["knowledge_map", graph.learner_level],
        )
        return graph, resolved.configured, err

    @staticmethod
    async def expand_node(
        db: Session,
        user: User,
        *,
        graph_id: uuid.UUID,
        node_id: str,
        provider: str | None = None,
        model: str | None = None,
    ) -> tuple[DynamicKnowledgeGraph, bool, str | None]:
        graph = DynamicKnowledgeService.get_user_graph(db, user, graph_id)
        existing_nodes = [DynamicKnowledgeNodeSpec.model_validate(n) for n in graph.nodes_json]
        existing_edges = [DynamicKnowledgeEdgeSpec.model_validate(e) for e in graph.edges_json]

        target_node = next((n for n in existing_nodes if n.id == node_id), None)
        if target_node is None:
            raise NotFoundError("Concept node not found inside this knowledge graph.")

        profile = PersonalizationService.get_profile_dict(user, level_override=graph.learner_level)
        guidance = PersonalizationService.format_prompt_guidance(profile)
        existing_labels = [n.label for n in existing_nodes]

        system_prompt = (
            "You expand a selected node inside a LEARNVERSE Concept Knowledge Graph.\n"
            "Generate 2 to 3 deeper sub-concepts NOT already in existing_labels.\n"
            "Return strict JSON matching:\n"
            '{\n  "new_nodes": [{"id": "node_sub_1", "label": "...", "category": "mechanism", '
            '"summary": "...", "equations": [], "examples": [], "prerequisites": [], '
            '"follow_ups": []}],\n'
            '  "new_edges": [{"id": "e_sub_1", "source": "<parent_id>", "target": "node_sub_1", '
            '"relationship": "expands_to"}]\n}\n'
            "Each new_edge MUST reference either parent node_id or another node in new_nodes."
        )
        user_prompt = (
            f"{guidance}\n"
            f"Root Topic: {graph.topic}\n"
            f"Node to expand (id={target_node.id}): {target_node.label} — {target_node.summary}\n"
            f"Existing labels to avoid duplicating: {existing_labels}"
        )

        expanded, resolved, err = await PersonalizationService.call_structured_llm(
            db,
            user,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            schema=_ExpandedSubgraphPayload,
            provider=provider,
            model=model,
            temperature=0.25,
        )
        if expanded is None:
            return graph, resolved.configured, err

        used_ids = {n.id for n in existing_nodes}
        id_remap: dict[str, str] = {}
        added_nodes: list[DynamicKnowledgeNodeSpec] = []
        base_angle = math.atan2(target_node.y - 255.0, target_node.x - 450.0)
        count = len(expanded.new_nodes)

        for idx, node in enumerate(expanded.new_nodes):
            clean_id = node.id
            if clean_id in used_ids:
                clean_id = f"{node.id}_{uuid.uuid4().hex[:4]}"
            id_remap[node.id] = clean_id
            used_ids.add(clean_id)
            offset_angle = base_angle + (idx - (count - 1) / 2.0) * 0.52
            node.id = clean_id
            node.depth = target_node.depth + 1
            node.x = round(max(60.0, min(840.0, target_node.x + 150.0 * math.cos(offset_angle))), 1)
            node.y = round(max(55.0, min(465.0, target_node.y + 125.0 * math.sin(offset_angle))), 1)
            added_nodes.append(node)

        target_node.expanded = True
        used_edge_ids = {e.id for e in existing_edges}
        added_edges: list[DynamicKnowledgeEdgeSpec] = []
        for edge in expanded.new_edges:
            edge.source = id_remap.get(edge.source, edge.source)
            edge.target = id_remap.get(edge.target, edge.target)
            if edge.source in used_ids and edge.target in used_ids:
                if edge.id in used_edge_ids:
                    edge.id = f"e_{uuid.uuid4().hex[:6]}"
                used_edge_ids.add(edge.id)
                added_edges.append(edge)

        # Guarantee every new node connects cleanly from parent if edge mapping skipped one
        connected_targets = {e.target for e in added_edges}
        for n in added_nodes:
            if n.id not in connected_targets:
                added_edges.append(
                    DynamicKnowledgeEdgeSpec(
                        id=f"e_{uuid.uuid4().hex[:6]}",
                        source=target_node.id,
                        target=n.id,
                        relationship="expands_to",
                    )
                )

        graph.nodes_json = [n.model_dump() for n in [*existing_nodes, *added_nodes]]
        graph.edges_json = [e.model_dump() for e in [*existing_edges, *added_edges]]
        db.commit()
        db.refresh(graph)
        return graph, True, None

    @staticmethod
    def list_user_graphs(db: Session, user: User, limit: int = 30) -> list[DynamicKnowledgeGraph]:
        return list(
            db.scalars(
                select(DynamicKnowledgeGraph)
                .where(DynamicKnowledgeGraph.user_id == user.id)
                .order_by(desc(DynamicKnowledgeGraph.updated_at))
                .limit(limit)
            ).all()
        )

    @staticmethod
    def get_user_graph(db: Session, user: User, graph_id: uuid.UUID) -> DynamicKnowledgeGraph:
        graph = db.scalar(
            select(DynamicKnowledgeGraph).where(
                DynamicKnowledgeGraph.id == graph_id,
                DynamicKnowledgeGraph.user_id == user.id,
            )
        )
        if not graph:
            raise NotFoundError("Dynamic knowledge graph not found.")
        return graph

    @staticmethod
    def delete_user_graph(db: Session, user: User, graph_id: uuid.UUID) -> None:
        graph = DynamicKnowledgeService.get_user_graph(db, user, graph_id)
        db.delete(graph)
        db.commit()
