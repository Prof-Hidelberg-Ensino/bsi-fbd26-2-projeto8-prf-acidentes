package prf.prf.entities;

import jakarta.persistence.*;

import java.math.BigDecimal;
import java.util.List;

/**
 * @version 0.1
 *
 * @author kauan-teles
 * STATUS: CONCLUÍDO
 */

@Entity
@Table(name = "unidade_prf")
public class UnidadePRF {

    @Id
    @Column(name = "id_unidade")
    private Long id;

    @Column(name = "delegacia")
    private String delegacia;

    @Column(name = "regional")
    private String regional;

    // Unidade Operacional Da PRF
    @Column(name = "uop")
    private String uop;

    @Column(name = "latitude_un")
    private BigDecimal latitude;

    @Column(name = "longitude_un")
    private BigDecimal longitude;

    @OneToMany(mappedBy = "unidadePRF")
    private List<Acidente> acidentes;

}
