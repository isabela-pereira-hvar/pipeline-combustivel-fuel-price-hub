INSERT INTO precos_combustivel (estado, data_coleta, preco_gasolina, preco_diesel)
SELECT estado, DATE(data_coleta), preco_gasolina, preco_diesel
FROM staging_precos_combustivel
ON DUPLICATE KEY UPDATE
    preco_gasolina = VALUES(preco_gasolina),
    preco_diesel   = VALUES(preco_diesel);