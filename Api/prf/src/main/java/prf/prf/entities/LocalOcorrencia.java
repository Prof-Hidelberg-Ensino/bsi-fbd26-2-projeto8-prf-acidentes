package prf.prf.entities;

import jakarta.persistence.*;
import lombok.Data;

import java.math.BigDecimal;
import java.util.List;

/**
 * @version 0.1
 *
 * @author kauan-teles
 * STATUS: CONCLUÍDO
 */

@Entity
@Table(name = "local_ocorrencia")
@Data
public class LocalOcorrencia {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "id_local")
    private Long id;

    @Column(name = "km")
    private BigDecimal km;

    @Column(name = "municipio")
    private String municipio;

    @ManyToOne(fetch = FetchType.LAZY ,optional = true)
    @JoinColumn(name = "id_rodovia", nullable = false)
    private Rodovia rodovia;

    @OneToMany(mappedBy = "localOcorrencia")
    private List<Acidente> acidentes;
}
