package prf.prf.entities.enums;

public enum ClassificacaoGravidadeENUM {
    SEM_VITIMAS("Sem Vítimas"),
    COM_VITIMAS_FERIDAS("Com Vítimas Feridas"),
    COM_VITIMAS_FATAIS("Com Vítimas Fatais"),
    IGNORADO("Ignorado");

    private String descricaoClassificacao;

    public String getDescricaoClassificacao() {
        return descricaoClassificacao;
    }

    public void setDescricaoClassificacao(String descricaoClassificacao) {
        this.descricaoClassificacao = descricaoClassificacao;
    }

    ClassificacaoGravidadeENUM(String descricaoClassificacao) {
        this.descricaoClassificacao = descricaoClassificacao;
    }
}
