package prf.prf.entities;

import jakarta.persistence.*;
import lombok.Data;
import prf.prf.entities.enums.ClassificacaoGravidadeENUM;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.time.LocalTime;
import java.util.List;

/**
 * @version 0.1
 *
 * @author kauan-teles
 * STATUS: EM ANDAMENTO
 */

@Entity
@Table(name = "acidente")
@Data
public class Acidente {

    @Id
    @Column(name = "id_acidente")
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "classificacao_gravidade", nullable = false)
    private ClassificacaoGravidadeENUM classificacaoGravidade;

    //Check
    @Column(name = "condicao_meteorologica")
    private String condicaoMeteorologica;


    @Column(name = "data_ocorrencia", nullable = false)
    private LocalDate dataOcorrencia;

    @Column(name = "horario", nullable = false)
    private LocalTime horario;

    @Column(name = "fase_dia", nullable = false)
    private String faseDia;

    //Check
    @Column(name = "latitude")
    private BigDecimal latitude;

    //Check
    @Column(name = "longitude")
    private BigDecimal longitude;

    //Check
    @Column(name = "sentido_via", nullable = false)
    private String sentidoVia;

    //Check
    @Column(name = "tipo_pista")
    private String tipoPista;

    //Check
    @Column(name = "tracado_via")
    private String tracadoVia;

    @Column(name = "uso_solo_urbano")
    private boolean usoSoloUrbano;

    @ManyToOne
    @JoinColumn(name = "id_local")
    private LocalOcorrencia localOcorrencia;

    @ManyToOne(fetch = FetchType.LAZY, optional = true)
    @JoinColumn(name = "id_unidade")
    private UnidadePRF unidadePRF;

    @OneToMany(mappedBy = "acidente")
    private List<AcidenteTemCausa> causas;

    @OneToMany(mappedBy = "acidente")
    private List<Pessoa> pessoasEnvolvidas;

    @OneToMany(mappedBy = "acidente")
    private List<AcidenteTemTipo> tipos;

    @OneToMany(mappedBy = "acidente")
    private List<Veiculo> veiculos;



}

