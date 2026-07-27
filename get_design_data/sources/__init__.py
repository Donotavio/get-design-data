"""Coletores por tipo de fonte.

Contrato: cada coletor expõe `collect(source, ctx) -> SourceResult` e é
responsável por escrever seus arquivos sob `ctx.output_dir`. Nenhum coletor pode
derrubar a execução: falhas viram `status='error'`/`'partial'` no manifesto.
"""
