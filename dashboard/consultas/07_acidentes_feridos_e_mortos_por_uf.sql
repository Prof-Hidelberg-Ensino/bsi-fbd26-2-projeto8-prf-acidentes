-- Acidentes, feridos e mortos por UF
SELECT uf,
       COUNT(DISTINCT id) AS acidentes,
       COUNT(DISTINCT (id, pesid)) FILTER (WHERE estado_fisico ILIKE 'les%') AS feridos,
       COUNT(DISTINCT (id, pesid)) FILTER (WHERE mortos > 0) AS mortos
FROM staging_acidentes_pessoa
GROUP BY uf
ORDER BY acidentes DESC;
