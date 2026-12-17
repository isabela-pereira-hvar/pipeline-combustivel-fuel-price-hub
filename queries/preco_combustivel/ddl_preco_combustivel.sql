CREATE TABLE IF NOT EXISTS precos_combustivel (
    estado         VARCHAR(2)    NOT NULL,
    data_coleta    DATE          NOT NULL,
    preco_gasolina DECIMAL(6,3)  NULL,
    preco_diesel   DECIMAL(6,3)  NULL,
    atualizado_em  TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP
                                 ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (estado, data_coleta)
);