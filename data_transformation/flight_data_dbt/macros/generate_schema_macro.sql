-- ============================================================
-- Makro: generate_schema_name
--
-- Vad gör den här filen?
--   Bestämmer vilket schema (mapp i databasen) varje modell hamnar i.
--   Normalt sätter dbt ihop namnen, t.ex. "main_staging".
--   Det här makrot gör att schemat bara heter det vi skrivit i
--   dbt_project.yml, t.ex. "staging", "intermediate" och "marts".
-- ============================================================

{% macro generate_schema_name(custom_schema_name, node) -%}

    {#- Standardschemat från profiles.yml -#}
    {%- set default_schema = target.schema -%}

    {%- if custom_schema_name is none -%}
        {#- Inget eget schema angivet: använd standardschemat -#}
        {{ default_schema }}
    {%- else -%}
        {#- Eget schema angivet: använd exakt det namnet -#}
        {{ custom_schema_name | trim }}
    {%- endif -%}

{%- endmacro %}
